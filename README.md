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
