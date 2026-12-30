from __future__ import annotations
import asyncio, ipaddress, os, re, socket, uuid
from pathlib import Path
from urllib.parse import urlparse, urljoin
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl

BASE = Path(__file__).resolve().parent.parent
STORAGE = Path(os.getenv("CLIP_STORAGE", "/tmp/clip-ai-storage")).resolve()
STORAGE.mkdir(parents=True, exist_ok=True)
MAX_BYTES = int(os.getenv("MAX_IMPORT_BYTES", "524288000"))
EXTS = {".mp4", ".webm", ".mov", ".mkv", ".m4v"}
PLATFORMS = {
 "YouTube": {"youtube.com","www.youtube.com","m.youtube.com","youtu.be"},
 "TikTok": {"tiktok.com","www.tiktok.com","vm.tiktok.com","vt.tiktok.com"},
 "Instagram": {"instagram.com","www.instagram.com"},
 "Facebook": {"facebook.com","www.facebook.com","m.facebook.com","fb.watch"},
}
app = FastAPI(title="CLIP.AI API", version="0.3.1")
class ImportRequest(BaseModel):
 url: HttpUrl

def platform(url: str):
 host = (urlparse(url).hostname or "").lower().rstrip(".")
 for name, domains in PLATFORMS.items():
  if host in domains or any(host.endswith("." + d) for d in domains): return name
 return None

async def public_ips(url: str):
 p = urlparse(url)
 if p.scheme not in {"http","https"} or not p.hostname or p.username or p.password:
  raise HTTPException(400, "URL HTTP/HTTPS inválida.")
 host = p.hostname.lower().rstrip(".")
 if host in {"localhost","localhost.localdomain"} or host.endswith(".local"):
  raise HTTPException(400, "Endereços locais não são permitidos.")
 try:
  rows = await asyncio.get_running_loop().getaddrinfo(host,p.port or (443 if p.scheme=="https" else 80),type=socket.SOCK_STREAM)
 except socket.gaierror:
  raise HTTPException(400, "Não foi possível localizar o servidor do link.")
 ips = {r[4][0] for r in rows}
 if not ips or any(not ipaddress.ip_address(x).is_global for x in ips):
  raise HTTPException(400, "Destino de rede privada bloqueado.")
 return ips

def connected_peer_ip(response: httpx.Response) -> str | None:
 try:
  stream = response.extensions.get("network_stream")
  peer = stream.get_extra_info("server_addr") if stream else None
  return str(peer[0]) if isinstance(peer, tuple) else None
 except Exception:
  return None

@app.get("/api/health")
async def health():
 return {"status":"ok","service":"CLIP.AI","version":"0.3.1"}

@app.get("/api/sources")
async def sources():
 return {"direct_video":{"available":True,"formats":sorted(EXTS)},"platform_pages":{"available":False,"message":"Integrações oficiais/autorizadas ainda não configuradas."}}

@app.post("/api/source-check")
async def source_check(body: ImportRequest):
 name=platform(str(body.url))
 if name:
  return {"platform":name,"can_import_now":False,"message":f"Link do {name} reconhecido, mas esta versão não baixa páginas dessa plataforma. É necessária integração oficial/autorizada."}
 return {"platform":"direct_url","can_import_now":True,"message":"Será verificado se o endereço entrega um arquivo de vídeo."}

@app.post("/api/import")
async def import_video(body: ImportRequest):
 current=str(body.url)
 name=platform(current)
 if name:
  raise HTTPException(422,f"Link do {name} reconhecido, mas ainda não há integração oficial/autorizada.")
 async with httpx.AsyncClient(timeout=httpx.Timeout(40,read=180),follow_redirects=False,headers={"User-Agent":"CLIP.AI/0.3.1"}) as client:
  response=None
  for _ in range(6):
   ips=await public_ips(current)
   try: response=await client.send(client.build_request("GET",current),stream=True)
   except httpx.HTTPError as exc: raise HTTPException(502,"Falha ao acessar a fonte: "+exc.__class__.__name__)
   peer = connected_peer_ip(response)
   if peer and (peer not in ips or not ipaddress.ip_address(peer).is_global):
    await response.aclose()
    raise HTTPException(400, "Destino de rede mudou durante a conexão; importação bloqueada.")
   if response.status_code in {301,302,303,307,308}:
    loc=response.headers.get("location"); await response.aclose()
    if not loc: raise HTTPException(502,"Redirecionamento sem destino.")
    current=urljoin(current,loc); continue
   break
  else: raise HTTPException(400,"Redirecionamentos demais.")
  if response is None or response.status_code<200 or response.status_code>=300:
   code=response.status_code if response else "desconhecido"
   if response: await response.aclose()
   raise HTTPException(502,f"A fonte respondeu com status {code}.")
  ctype=response.headers.get("content-type","").split(";")[0].lower()
  ext=Path(urlparse(current).path).suffix.lower()
  if not ctype.startswith("video/") and ext not in EXTS:
   await response.aclose()
   raise HTTPException(415,"O endereço não entregou vídeo direto. Use URL de MP4, WebM, MOV ou MKV.")
  if ext not in EXTS:
   ext={"video/mp4":".mp4","video/webm":".webm","video/quicktime":".mov","video/x-matroska":".mkv"}.get(ctype,".mp4")
  length=int(response.headers.get("content-length") or 0)
  if length>MAX_BYTES:
   await response.aclose(); raise HTTPException(413,"Vídeo acima do limite de 500 MB.")
  filename=uuid.uuid4().hex+ext; target=STORAGE/filename; total=0
  try:
   with target.open("wb") as out:
    async for chunk in response.aiter_bytes(1024*1024):
     total+=len(chunk)
     if total>MAX_BYTES: raise HTTPException(413,"Vídeo acima do limite de 500 MB.")
     out.write(chunk)
  except Exception:
   target.unlink(missing_ok=True); raise
  finally: await response.aclose()
 return {"filename":filename,"size_bytes":total,"video_url":"/media/"+filename}

@app.get("/media/{filename}")
async def media(filename: str):
 if not re.fullmatch(r"[a-f0-9]{32}\.(mp4|webm|mov|mkv|m4v)",filename): raise HTTPException(404,"Arquivo não encontrado.")
 path=(STORAGE/filename).resolve()
 if path.parent!=STORAGE or not path.is_file(): raise HTTPException(404,"Arquivo não encontrado.")
 return FileResponse(path)

app.mount("/",StaticFiles(directory=BASE,html=True),name="web")
