# Interface da Rodada 10

Chromium 156.0.8078.79 com Playwright, sessão fictícia em domínio reservado, SQLite temporário por execução, sem banco de produção. As capturas representam o primeiro quadro visível de AF Editorial, Conversas e Vídeo e perfil, sem arquivos de clientes. Larguras de 360 a 430 usam emulação de toque. Sem validação de aparelho físico, Safari, Firefox, OAuth real ou Postgres.

## Comparação

[Comparação das 36 capturas, em 18 pares](comparacao.pdf). Os PNG ficam na pasta irmã do repositório `../r10-ui` para manter o pacote sem imagens avulsas.

Baseline em 8ceb75b. Tanto em [antes](antes/medicoes.json) como em [depois](depois/medicoes.json), as 14 abas abriram com texto em cada largura. Em cada série foram 84 navegações, nenhum erro JavaScript não tratado, nenhuma resposta HTTP de erro e nenhum excesso de largura do documento. A medição não exclui recortes internos em componentes ou estados não exercitados.

| Largura | Altura | Vídeo antes | Vídeo depois | Linhas de pixels diferentes nos três pares, índice inicial zero |
|---|---|---|---|---|
|360|844|Postgres conectado|SQLite local|22–43|
|390|844|Postgres conectado|SQLite local|13–56|
|430|844|Postgres conectado|SQLite local|22–46|
|768|1000|Postgres conectado|SQLite local|21–47|
|1366|1000|Postgres conectado|SQLite local|23–49|
|1920|1000|Postgres conectado|SQLite local|23–49|

Comparação RGB com Pillow `ImageChops.difference(a,b).getbbox()` nos 18 pares. A diferença ficou limitada ao cabeçalho. A aplicação exibia “Postgres conectado” em SQLite. Após a correção, o teste exige “SQLite local” nas seis larguras. A 390 px foram testados ainda três estados simulados na resposta de /api/state, com Postgres saudável, infraestrutura pendente e tipo desconhecido.

## Provas complementares

- R4 passou. Detectou uma pausa, exercitou recusa, aceite e restauração. FFprobe e FFmpeg verificaram exportação 540 × 960 em WebM VP8/Opus (2,82 s de áudio), WebM VP9/Opus (3,24 s) e MP4 VP9/Opus (2,74 s). O decodificador sinalizou DTS não monotônico ao converter áudio do segundo formato para PCM. As asserções de duração, áudio e imagem passaram, mas ainda falta investigar a regularidade dos timestamps. Sem prova de Full HD.
- R5 passou. Testou fallback SRT/VTT, reabertura de projeto com mídia, restauração, rejeição de cópia inválida e mídia corrompida, WebM sem MIME e fila local com falha e nova tentativa. Nenhuma transcrição positiva real foi demonstrada.
- Uso passou. Decodificou 45 WebP, validou capacidade 95/95, retry de miniatura após interrupção induzida, Marca, Público, criação de 1 e 3 peças, isolamento CRM e controles de cinco painéis em 360, 390 e 430 px.

- R7 passou antes e após o ajuste de derivações. Testou perfil, estratégia, cinco rascunhos, insights, referências de texto, URL simulada e PDF, confirmação e preservação da aprovada.
- R8 passou antes e após o ajuste de derivações. Validou Horizonte (360), Coluna (390) e Alvorada (430), edição, recarga, aprovação da derivada e PNG 1080 × 1350 byte a byte idêntico à prévia.

## Reprodução

Na raiz com Python, Playwright, Chromium, Pillow, ReportLab, FFmpeg e FFprobe instalados. Usar o script da rodada 10 com a base para a primeira série e com o código corrigido para a segunda. Cada comando atualiza somente a série indicada. As provas complementares usam os scripts existentes com bloqueio adicional de rede externa no contexto. A R7 responde localmente à URL simulada em rota da própria página.

```bash
python tools/auditoria_r10.py antes
python tools/auditoria_r10.py depois
python tools/auditoria_r10.py comparar
node --check static/app.js
PYTHONPATH=tools python - <<'PY'
import runpy
from playwright.sync_api import Browser, BrowserContext
def isolar(original):
    def isolada(self, *a, **kw):
        p = original(self, *a, **kw)
        p.context.route("**/*", lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1:") else r.abort())
        return p
    return isolada
for cls in (Browser, BrowserContext):
    cls.new_page = isolar(cls.new_page)
for n in ("rodada4", "rodada5", "uso", "rodada7", "rodada8"):
    runpy.run_path(f"tools/auditoria_{n}.py",run_name="__main__")
PY
```
