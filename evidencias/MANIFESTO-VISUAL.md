# Manifesto visual — evidências da plataforma do André

Identidade: preto `#000000` e dourado `#E7D49E` / `#C9A227`.
Rodapé em toda arte: `André Fernandes | Corretor de Imóveis | CRECI 265764-F`
Selo discreto em toda arte: `LOGO/FOTO OFICIAIS PENDENTES` (nenhum logo/foto inventado).
Sem promessa de aprovação, taxa, subsídio, valor liberado ou viralização.
Sem valores monetários: o carrossel de FGTS é explicativo e rotula a ausência de valores.
CTA único de WhatsApp por peça (no card/tela final dos carrosséis e stories), idêntico na arte e em `legendas.txt`.
Família Carlos/Sandra/Duda/Bob apenas em `familia.png`, com aviso “Personagens fictícios” na arte.
Stories sem hashtags (arte e legenda).

| Arquivo | Dimensões verificadas (PIL) | Palavra-chave |
|---|---|---|
| `carrossel-1/card-1.png` | 1080x1350 | COMEÇO |
| `carrossel-1/card-2.png` | 1080x1350 | COMEÇO |
| `carrossel-1/card-3.png` | 1080x1350 | COMEÇO |
| `carrossel-1/card-4.png` | 1080x1350 | COMEÇO |
| `carrossel-1/card-5.png` | 1080x1350 | COMEÇO |
| `carrossel-2/card-1.png` | 1080x1350 | FGTS |
| `carrossel-2/card-2.png` | 1080x1350 | FGTS |
| `carrossel-2/card-3.png` | 1080x1350 | FGTS |
| `carrossel-2/card-4.png` | 1080x1350 | FGTS |
| `carrossel-2/card-5.png` | 1080x1350 | FGTS |
| `reels-1-capa.png` | 1080x1920 | ALUGUEL |
| `reels-2-capa.png` | 1080x1920 | ENTRADA |
| `stories-1/tela-1.png` | 1080x1920 | MAPA |
| `stories-1/tela-2.png` | 1080x1920 | MAPA |
| `stories-1/tela-3.png` | 1080x1920 | MAPA |
| `stories-2/tela-1.png` | 1080x1920 | SALDO |
| `stories-2/tela-2.png` | 1080x1920 | SALDO |
| `stories-2/tela-3.png` | 1080x1920 | SALDO |
| `autoridade.png` | 1080x1350 | CONFIANÇA |
| `familia.png` | 1080x1350 | FAMÍLIA |
| `QA-folha-de-contato.png` | 2150x2660 | — |
| `video/reels-exemplo.mp4` | 1080x1920 | PASSO |

## Vídeo (ffprobe)
- Arquivo: `video/reels-exemplo.mp4`
- Duração: 12.00s
- Vídeo: h264 1080x1920, 30/1 fps, pix_fmt yuv420p
- Áudio: aac (silencioso, placeholder para gravação real)
- Tamanho: 310026 bytes

## Arquivos de apoio
- `legendas.txt` — legenda completa de cada peça (identificação profissional + CTA único idêntico ao da arte)
- `video/legendas.srt`, `video/teleprompter.txt`, `video/roteiro-cenas.md`, `video/checklist-gravacao.md`
- `video/frames/cena-1.png` … `cena-6.png` — frames PIL do vídeo (1080x1920)
- Script gerador: `../tools/gerar_evidencias_visuais.py` (Python + PIL + ffmpeg)

## Limites
- Logo e foto oficiais pendentes: selo aplicado, quadro de foto vazio em `autoridade.png`.
- Vídeo é exemplo com frames de texto e áudio silencioso; voz/trilha entram na gravação real do André.
- Nada aprovado nem publicado; publicação continua manual, decisão do André.
- Foto da família: `media-generation-regenerar-com-uma-identidade-s-0-3f39a7df-2f6f-4dd9-933f-54f1358c11e8.webp` (aprovada), com aviso de personagens fictícios logo abaixo da foto.
