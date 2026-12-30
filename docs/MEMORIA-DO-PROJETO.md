> **R11–R20** · O banco v4 guarda histórico. Mídia local e fila exigem cópia separada. [Relatório atual](ENTREGA-R11-R20.md). O registro abaixo é histórico.

# Memória do projeto

André orienta compradores em toda São Paulo. Zona Sul pode ser campanha. Preserve a comunicação autoral, a Bíblia e o acervo. O comparativo de referências é pesquisa histórica. Não atribua experiências inventadas ao proprietário. Para contexto, consultar INVENTARIO-E-CAUSA-RAIZ, ARQUITETURA-E-SEGURANCA, MISSAO-P6-P8, RODADA-4, 5, 7 e 8.

| Fronteira atual | Módulos e estado |
|---|---|
| Entrada e API | app.py, ThreadingHTTPServer, OAuth Google, sessão e CSRF. SQLite local, psycopg em produção. Autenticação externa simulada nos testes. |
| Conteúdo | data e acervo, fonte_unica.py, estrategia.py, oficina.py e carrossel.py. Perfil, briefing, semana, referência e refinamento. groq_client.py só com mock neste trabalho. |
| Legado | engine.py, editorial.py, studio.py, compliance.py e travas.py mantêm geração, funil, versões e verificações próprias. A API também implementa avaliação e aprovação em app.py. Evitar divergência ao modularizar. |
| Arte | af_editorial.py, fonts, static/af.js, Pillow e SVG. Dez famílias, proteção manual, prévia e verificação de pixels. Miniaturas privadas limitadas, sem originais no servidor. |
| Interface | static/index.html, style.css, app.js, estrategia.js e pdfjs. Marca, galeria, calendário, resultados, CRM e assistência manual. Sem etapa de build. |
| Mídia | static/local.js e projeto.js, navegador, IndexedDB e pacote .andre. A cópia do servidor não recupera mídia exclusiva do aparelho. |
| Apoio | mcp_oficina.py local, tools para auditoria e operações, tests para regressão, evidencias para resultados sintéticos. render.yaml descreve infraestrutura, sem implantação nesta rodada. |

A R7 integrada à main foi seguida pela R8 visual na branch intermediária e pela R9 de startup e autoria. A especificação de 50 seções vem do PR #7. O escopo atual termina na estabilidade R10.
