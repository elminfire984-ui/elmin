# CLIP.AI

MVP sem login para importar URLs diretas de arquivos de vídeo e criar cortes manuais no navegador.

## Deploy no Render

Este repositório inclui um Dockerfile e render.yaml para deploy como Web Service no plano gratuito do Render.

- Health check: /api/health
- Importação direta: POST /api/import
- Verificação de fonte: POST /api/source-check
- Estado das integrações: GET /api/sources
- Mídia importada: /media/{filename}

## Limitações da versão

Esta versão não baixa páginas do YouTube, TikTok, Instagram ou Facebook. Reconhece esses domínios e informa que é necessária integração oficial/autorizada. Aceita apenas URLs HTTP(S) que entreguem diretamente um arquivo de vídeo suportado.

Ainda não inclui transcrição Whisper, seleção automática de momentos por IA ou renderização FFmpeg no servidor. O armazenamento no plano gratuito do Render é efêmero: arquivos podem desaparecer após reinícios ou redeploys. O serviço pode suspender por inatividade.

Não use com conteúdo sem autorização. Antes de abrir para uso público, acrescente limites de requisição, monitoramento, política de retenção e controles contra abuso.

## Publicar no Render (gratuito)

1. Abra o [Render Dashboard](https://dashboard.render.com/).
2. Conecte sua conta GitHub ao Render, se ainda não estiver conectada.
3. Selecione **New → Blueprint**.
4. Conecte o repositório `elminfire984-ui/elmin`, branch `main`.
5. Revise o serviço `clip-ai` e clique em **Deploy Blueprint**.
6. Quando o deploy terminar, abra a URL `onrender.com` exibida pelo Render e teste `/api/health`.

Também é possível iniciar pela página [New Blueprint](https://dashboard.render.com/blueprints).

O plano gratuito pode suspender o serviço após 15 minutos sem atividade e não oferece disco persistente. Vídeos importados são temporários e podem sumir após reinícios/redeploys. O processamento por IA ainda não está incluído.
