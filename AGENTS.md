# AF Creative Studio · orientação para continuidade

Ferramenta pessoal de André Fernandes para comunicação imobiliária em São Paulo, com foco em MCMV. Objetivo de cada jornada é uma peça útil, verificável e revisada, com acompanhamento comercial manual. Preserve marca e autonomia do titular.

## Antes de editar

Leia docs/CONTINUAR-DAQUI.md, ESTADO-ATUAL, DECISOES-TECNICAS, PENDENCIAS e PROMPT-MESTRE-AF-CREATIVE-STUDIO em docs. Confira git status -sb, remotos, commits exclusivos e PRs. Use o checkout isolado existente no Cloud e uma branch por rodada. Não crie worktree sem solicitação. R10 depende do PR #6. O PR #9 reúne a entrega parcial R11–R20 sobre #8. Consulte docs/ENTREGA-R11-R20.md e confira a base antes de continuar. Preserve mudanças alheias, evite reescrever histórico. PR somente em draft, sem merge. O roadmap não autoriza execução.

## Onde trabalhar

app.py reúne HTTP, Google OAuth, sessões, CRUD e compliance. backend/ concentra persistência, projetos, CRM e regras editoriais locais. O navegador carrega static/index.html, style.css e JS puro. Veja docs/MEMORIA-DO-PROJETO.md para os motores e as fronteiras de dados. Mantenha SQLite descartável nos testes e Postgres obrigatório em produção. Proteja host, cookie, CSRF, titular, checksums, limites de mídia, contratos antigos e recuperação. Use Banco.transacao para o ciclo de leitura e gravação. Para nova conversa gere uma chave por intenção. Peças derivadas passam por _derivar, sem aprovação transferida.

## Limites e qualidade

- Sem credenciais, dados reais, originais ou backups privados no Git, relatórios, logs ou chat. Nada de produção, deploy, gasto, serviço pago, contato social ou publicação automática. Fila só assistida. MCP apenas local com confirmação.
- Sem promessas de crédito, depoimentos ou números inventados. Verifique fontes, vigência, direitos e voz. CRECI somente por comando explícito de André. Marca d’água em faixa segura, nunca sobre rosto. Preserve família, texto exato, cor e CTA livres. Sem aprovação global de calendário. Exija revisão individual de cada versão.
- Preserve contraste, navegação por teclado, foco, legibilidade, hierarquia e uso por toque. Compare a prévia com exportação e recarga. Identifique material sintético e diferencie testes locais de homologação externa.

## Execução na raiz

Use Python 3.12 em venv fora do checkout e Node 24. Instale com python -m pip install -r requirements.txt. Em shell isolado de qualquer credencial, execute python -m unittest discover -s tests -v e node --test tests/*.test.js antes e depois. Confira node --check nos JS de static. A auditoria tools/auditoria_r10.py usa Playwright, Chromium e dependências opcionais descritas em evidencias/r10/ui/README.md. Não execute ferramentas de backup de produção. Registre comandos, falhas, skips, riscos e provas em docs/PROGRESSO.md e atualize continuidade a cada etapa.
