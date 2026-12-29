# André | Da pauta à conversa qualificada

## A. Mapa de evidências

Base remota e local edad999. Leitura pública de [André](https://plataforma.andrefernandescorretor.com.br), [Dalea](https://usedalea.ai/en), [Planable](https://planable.io) e [Metricool](https://metricool.com) bloqueada no proxy (403 antes de alcançar os sites). A comparação usa COMPARATIVO-REFERENCIAS.md e as hipóteses do briefing. Não há evidência para atribuir à Dalea especificamente editor, MCP, três roteiros ou qualquer preço. Validar depois com a página pública e uma demonstração autorizada usando o mesmo tema de primeiro imóvel. Medir tempo até rascunho, fontes, possibilidade de revisão e destino dos dados.

|Referência e proposta documental|Situação em edad999|Oportunidade e impacto/esforço|
|---|---|---|
|Dalea, assistência de IA para criar conteúdo de marketing|editorial.py e engine.py geram semanas e persistem marca em SQLite separado. A interface principal tem Marca fixa, criação manual e P2-001. Falta ligar contexto editável à criação em lote.|Alta/médio. Três ângulos para uma dúvida real com fonte e roteiro revisável|
|Predis, produção visual em escala|SVG por página e ativos autorizados com WebP, sem corte de vídeo na interface|Média/médio. Testar trechos antes de investir em renderização|
|Planable, revisão em equipe|Autoria, versão, histórico e trava de exportação individuais. Falta visão do trabalho pendente|Alta/baixo. Fila calculada com próxima ação|
|Metricool, análise social multicanal|P5 considera duplicidade, origem comprovada e amostra, sem leitura automática de perfis|Alta/baixo. Revisar bio e CTA junto das conversas qualificadas|
|8digit Planner, organização temporal|P4 já contém planejamento e conflitos, aprovação bloqueada|Fora do pacote. Nenhum agendamento|

O diferencial demonstrável no código é combinar fonte, data e premissas financeiras, controle de promessas e ativos, aprovação humana e CRM imobiliário. Não inferimos ausência desses recursos em concorrentes. O maior risco de copiar uma solução horizontal seria aumentar volume sem melhorar visitas qualificadas.

## B. Ativo próprio

Começar com André como único operador. Registrar dúvidas recorrentes sem dados pessoais, transformar cada uma em educação, comparação e convite. Usar a palavra da peça na conversa e registrar origem comprovada em P3. Na revisão seguinte, consultar P5, selecionar uma objeção e repetir. Medir minutos até três rascunhos, fração aproveitada, retorno semanal, qualificadas por origem e visitas realizadas. Ausência de registro continua desconhecida. Não atribuir vendas sem evidência.

Primeiro retorno potencial via economia de preparação e visitas do próprio negócio. Após quatro ciclos, comparar com a linha de base manual. Se houver uso recorrente e ganho de tempo, validar interesse de outros corretores em oficina com modelos genéricos ou licença por operador. Antes de vender, decidir direitos de marca, revisão normativa, isolamento por cliente e suporte. Sem compartilhar leads, contratar APIs ou iniciar cobrança.

## C. Roadmap e contrato de entrega

Um pacote aditivo. Neon mantém schema 3, JSON na chave estado, compatível com SQLite e leitura antiga. Sem DDL. O estado inteiro ainda sofre risco de última escrita em abas simultâneas. Usar um operador e uma aba. Antes de equipe, implementar revisão otimista transacional para todos os gravadores. Todas as escritas web passam por sessão, CSRF, disponibilidade e auditoria em app.py.

### P6 • Estratégia
- oficina.py, app.py e static/{index.html,app.js}. Em Oficina, 5 min para público e tom, 5 para tema e referências, 10 para três roteiros, 10 para revisão na Biblioteca. Meta a cronometrar com André.
- POST /api/oficina/plano grava oficina {publico,tom,tema,referencias,modelo,bio} e três entradas pecas com IDs próprios, roteiro, páginas e origem. Referências textuais por linha, sem download nem cópia para a arte. Dois modelos tipográficos. Aceite com reload, três rascunhos distintos, CTA, SVG sem foto, CRECI desligado e nenhuma data. Testar payload inválido, duplicação e acesso indevido.
- Próximo incremento após uso real seria versionar preferências separadamente e medir tempo de revisão. Não misturar automaticamente registros do motor legado.

### P7 • Revisão
- static/app.js e CSP em app.py. Prévia local com intervalo ajustável e sugestão de duração. Sem upload, sobreposição em rosto ou arquivo final. Nenhum vídeo no Neon. GET /api/state fornece bio, peças e resultados. Diagnóstico heurístico de perfil declarado e conteúdo próprio, sem coleta de rede social.
- Aceite com bio incompleta, dados ausentes e vídeo local com limites válidos e inválidos. Conferir início, pausa no fim e descarte ao trocar arquivo. Riscos de codec e precisão de prévia. Para render futuro, decidir formatos e orçamento de CPU, guardar somente cortes por peça e versão e reservar faixa externa ao quadro para marca.

### P8 • Controle manual
- Oficina deriva fila de pecas e compliance via GET /api/state. Detalhe, aprovação e POST /api/pecas/exportar seguem fluxo existente. Nenhuma tabela, worker, data ou envio. Aceite com retorno ao rascunho e bloqueio de exportação sem aprovação.
- mcp_oficina.py via stdio local, ferramentas puras para planejar e revisar. Não conectar a produção. Testar negociação, descoberta, chamada e rejeição de ferramentas desconhecidas. Para futura integração autenticada decidir escopos, revogação e trilha de auditoria antes de permitir leitura privada. Nenhuma ação de aprovação via MCP.

## D/E. Evidências e operação

- Histórico examinado com git log e conferência de origin HEAD. 7e96254 (P0), ac52cb7 e b1b97ac (backup e estúdio), 3a3719e, 84b69f5 e 9b7bdd5 (marca e CRECI), edad999 (CRM, planejamento e resultados). Inspeção do estado acumulado, sem executar cada versão histórica.
- app.py centraliza OAuth, CSRF, persistência, arte, avaliação, exportação e rotas. Tabelas estado, schema_migrations, audit_logs e ativos. P4 já admite registros manuais de status sob condições. A Oficina não escreve em calendário nem registra agendamento. engine.py e studio.py continuam separados do servidor principal.
- Diff aditivo em app.py, static/index.html e static/app.js. Lógica compartilhada em oficina.py, servidor em mcp_oficina.py. Edição de roteiro e páginas na fila reutiliza POST /api/pecas/atualizar com histórico. Sem nova dependência. Referências são notas de origem, não evidência validada de condições comerciais. A geração usa modelos fixos de orçamento, trajeto e visita. Revisar adequação de cada ângulo ao tema antes de aprovar.
- Para usar MCP, configurar cliente local para iniciar python mcp_oficina.py na raiz via stdio. Versão 2025-06-18. Descobrir com tools/list. Chamar planejar com tema, publico, tom direto ou acolhedor e modelo guia ou pergunta. Chamar revisar com bio. O retorno é texto JSON. Sem acesso à sessão ou persistência e sem registro automático no cliente.
- Validação reproduzível na raiz com python -m unittest discover -s tests -v e node --check static/app.js. Base 78 aprovados e 1 ignorado. Com tests/test_oficina.py e acréscimo em tests/test_p3_p4_p5.py, 82 aprovados e 1 ignorado (test_skill_cobre_cenarios, skill fora do pacote). HTTP com SQLite temporário e sessão de teste, MCP por subprocesso. Chromium local 390 × 850 com WebM sintético de 3 s, criação, rejeição de fim maior que a duração, pausa do trecho e abertura da arte. Prévia por timeupdate, sem precisão de quadro.
- Antes de liberar, conferir backup privado restaurável, validar homologação isolada com Postgres e OAuth de teste, conferir dimensões reais da arte e cronometrar a sessão com André. Após aprovação explícita, um único deploy da revisão aceita, verificar healthz, login, Oficina, Biblioteca e CRM. Se houver regressão, voltar à versão anterior preservando banco e backup. Não restaurar dados automaticamente. Nenhuma dessas operações de produção foi executada.
## Rodada 2 • Oficina e kit de marca

Expansão incremental de 5c7fdfa na mesma branch para revisão de André. Manter em rascunho. Sem merge ou deploy.

### Alterações
- P6 em carrossel.py, oficina.py e app.py. Oito modelos originais com sequências e grafismos diferentes, além de Guia e Pergunta da rodada 1. SVG tipográfico 1080 × 1350, faixa de assinatura separada e registro profissional somente por comando. Kit com três cores, tamanho máximo, entrelinha, alinhamento, contraste e posição. Cópia dos ajustes por peça. Um roteiro por etapa do funil.
- static/app.js e static/style.css. Texto exato independente, edição dos rascunhos, referências TXT ou coladas, análise local opcional de luminosidade de PNG/JPEG e sugestão separada com verificação de compliance. P7 adiciona marcação de início e fim pelo cursor do vídeo e orientações para a bio. P8 ordena bloqueios, revisão e aprovadas na fila manual.
- mcp_oficina.py oferece modelos, planejar e revisar via stdio, sem acesso ao banco. Nenhuma nova dependência, conexão social ou alteração do calendário.

### Evidências
- Base da rodada 1 com 82 aprovados e 1 ignorado. Rodada 2 com 90 testes, 89 aprovados, zero falhas e 1 ignorado (test_skill_cobre_cenarios, skill fora do pacote). Comandos na raiz `python -m unittest discover -s tests -v`, `node --check static/app.js` e `git diff --check`.
- tests/test_oficina.py percorre os oito modelos e as páginas dos três roteiros, compara SVGs repetidos e verifica texto, ajustes, assinatura, funil, referência e catálogo MCP. tests/test_p3_p4_p5.py cobre autenticação, CSRF, persistência, bloqueio de promessa, exportação literal e invalidação da aprovação ao mudar a cor.
- Chromium 390 × 850 em SQLite temporário. Referência TXT com promessa detectada, PNG escuro sintético, ausência de rolagem horizontal, plano Lista, edição, prévia WebM com intervalo inválido e pausa, criação de arte exata. Sem contato com produção.

### Limites
A leitura de texto e bio usa regras e sugestões editoriais fixas. A imagem é avaliada no navegador por brilho e variação, sem OCR ou interpretação semântica. Não há garantia de originalidade ou conformidade jurídica automática. Revisão humana obrigatória. Prévia de vídeo sem render final, MCP sem dados privados e meta de 30 minutos ainda sem cronometragem com André. Neon, OAuth real e validação direta das fontes públicas continuam pendentes.

### Como conferir antes de aprovar

1. Em Oficina, escolher Capa forte, Lista de verificação, Mito e realidade, Passo a passo, Comparativo, Prova documental, Bastidores ou Convite à ação. Prova orienta a buscar evidências, sem inventar depoimentos.
2. Ajustar o kit e preencher tema e público. Importar TXT de até 2.000 caracteres ou colar a referência e escolher Analisar. O texto passa pelo servidor da plataforma e acompanha os rascunhos como referência. Usar apenas material autorizado sem dados pessoais. A imagem opcional de até 4 MB fica no navegador. Conferir a sugestão antes de aproveitar qualquer ideia.
3. Criar o plano por POST /api/oficina/plano. A memória fica em estado.oficina e a comparação com o último plano evita repetição imediata. O kit da peça fica em arte.kit. A sequência é topo (orçamento), meio (trajeto), fundo (visita). A fila prioriza risco, por isso a ordem visual pode diferir do funil.
4. Para arte literal, abrir Texto exato e preencher uma a dez caixas, cada uma com até 400 caracteres. POST /api/oficina/exato usa o grafismo do modelo e somente o texto informado, além da assinatura. Quebras visuais e redução de fonte são automáticas. Textos que excedem a área são recusados. A descrição SVG conserva o original. Conferir emojis, fontes e contraste livre no dispositivo de destino.
5. Em Editar roteiro e páginas, selecionar Aplicar ajustes atuais do kit para a peça desejada. Alterações em peças não afetam as outras. Na fila, usar Revisar peça e conferir compliance. A exportação segue exigindo aprovação. POST /api/oficina/analisar apenas devolve diagnóstico e sugestão, sem salvar, aprovar ou publicar.
