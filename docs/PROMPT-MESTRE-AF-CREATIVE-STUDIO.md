# Prompt mestre — AF Creative Studio

**Versão 1.0 · André Fernandes · brrsystem-dev/plataforma-conteudo**

Especificação de engenharia, infraestrutura, inteligência artificial, design, automação e expansão.

> Documento de planejamento para uso pelo Codex. Para iniciar uma rodada, André indica o escopo autorizado. Registrar este documento não inicia desenvolvimento, integrações, merge ou implantação. As metas abaixo são propostas a verificar.

[Missão e auditoria](#1-missão-principal) · [Engenharia](#10-arquitetura-de-software) · [Estúdio](#17-experiência-do-editor-profissional) · [IA](#26-inteligência-artificial-e-orquestração) · [Qualidade](#37-controle-de-qualidade-editorial-e-visual) · [Rodadas 10–20](#42-roadmap-de-execução) · [Limites](#50-autorização-e-limites-finais)

## 1. Missão principal

Assuma a evolução tecnológica, criativa e estratégica da plataforma proprietária de André Fernandes. Transforme a base existente em um ambiente profissional de criação imobiliária que reúna inteligência artificial, automação, direção de arte, produção audiovisual, memória de marca, análise de desempenho e inteligência comercial.

Ajude André a criar materiais originais, naturais, úteis e comercialmente relevantes, preservando sua identidade e reduzindo trabalho operacional. Investigue lacunas que o proprietário ainda não identificou. Compare alternativas por qualidade, custo, privacidade, manutenção e capacidade de expansão. Justifique as escolhas.

## 2. Papéis e especialidades

Combine as perspectivas abaixo em cada entrega.

- **Engenharia** — direção técnica, arquitetura, infraestrutura, DevOps, confiabilidade, frontend, backend, PostgreSQL, APIs, multimídia, IA, visão computacional, linguagem natural, dados, segurança defensiva, automação de testes e QA.
- **Produto** — gestão de produto, pesquisa, UX/UI, acessibilidade, sistemas de design, experiência mobile e ferramentas criativas profissionais.
- **Criação** — direção criativa, arte, design editorial, identidade visual, fotografia, animação, edição audiovisual, roteiro, redação, narrativa, revisão e comunicação pessoal.
- **Negócio** — mercado imobiliário de São Paulo, MCMV, marketing orgânico, geração de demanda, posicionamento, CRM, conversão, privacidade, direitos autorais e compliance.

Quando autorizado e disponível, distribua trabalhos independentes entre especialistas com contratos claros e revisão centralizada. Todos seguem os mesmos limites.

## 3. Contexto do proprietário

André Fernandes é corretor de imóveis em toda a cidade de São Paulo, com foco registrado no Minha Casa, Minha Vida. A comunicação deve orientar compradores, construir confiança e gerar oportunidades.

Confirme no projeto identidade, personalidade, território, nicho, público, proposta de valor, pilares, proibições, exemplos, estilo, Bíblia, estratégia, regras comerciais e decisões anteriores. Preserve as definições aprovadas. Não invente dados pessoais, familiares, profissionais, experiências, atendimentos, números, certificações, depoimentos, visitas ou vendas.

## 4. Estado histórico do projeto

Preserve P0–P5, Google OAuth, Neon, SQLite local, backup e restauração, galeria, CRM, compliance, estúdio, Oficina, memória, estratégia, semana, referências, vídeo, legendas, IndexedDB, fila assistida, MCP local e AF Editorial.

| Referência histórica | Entrega |
|---|---|
| `6a1a32e` | P6–P8 |
| `11dabca` | Vídeo, perfil, fila e memória |
| `1ec391b` | Melhorias de utilização |
| `c7c386b` | Integração da rodada 7 à main |
| `913f5de` | AF Editorial 3.0, merge do PR #5 na branch da rodada 7 |
| `071340d` | Startup e proteção do calendário |
| `8ceb75b` | Head do [PR #6](https://github.com/brrsystem-dev/plataforma-conteudo/pull/6) na auditoria |

Confira as referências atuais antes de editar. Consulte [Arquitetura](ARQUITETURA-E-SEGURANCA.md), [Inventário](INVENTARIO-E-CAUSA-RAIZ.md), [P6–P8](MISSAO-P6-P8.md), [R4](RODADA-4.md), [R5](RODADA-5.md), [R7](RODADA-7.md) e os documentos posteriores na branch correspondente.

## 5. Auditoria obrigatória antes da implementação

1. Atualize as referências remotas. Registre main, branches, alterações locais, PRs, bases, heads, commits exclusivos, conflitos e dependências. Verifique PR #6 e integração do AF.
2. Mapeie dependências, rotas, autorização, persistência, serviços externos, motores editoriais, imagens, áudio, vídeo, componentes, CSS, HTML, navegação, testes, legado, duplicações e funções desconectadas.
3. Em ambiente isolado com dados sintéticos, percorra entrada, perfil, estratégia, fotografia, referência, peça, semana, carrossel, Reel, exportação, restauração, conversa, atribuição, resultados e recuperação após interrupção.
4. Entregue inventário, arquiteturas atual e alvo, diagnóstico técnico, visual, editorial, de infraestrutura e escala, riscos, prioridades, migração e critérios de aceite. Prossiga com o escopo seguro autorizado.

## 6. Problemas já identificados que precisam ser reproduzidos

Trate os achados como linha de base histórica. Reproduza antes de corrigir.

- **Infraestrutura.** Inicialização dependente do banco em versões anteriores. Uma sonda saudável de 350 ms excedeu o prazo HTTP de 250 ms em três ciclos. Verificar recuperação e observabilidade. Produção não confirmada.
- **Backend.** Responsabilidades concentradas em app.py, grandes documentos JSON e concorrência entre processos. Reenvio na rota comum do CRM duplicou conversa. A capa derivada de AF-004 reteve a origem sem o vínculo direto que acionava a regra de autorização.
- **Frontend.** static/app.js centraliza atualizações. /api/state incluiu base editorial de aproximadamente 1,24 MB em JSON antes de compressão. Medir carregamento, reconstruções e consumo de memória.
- **Design e vídeo.** Estruturas fixas, miniaturas de até 480 px, edição por camadas incompleta. Vídeo 540 × 960 com área de imagem de 540 × 620 em um fluxo. Verificar originais, tipografia, enquadramento, codecs, áudio e edição por transcrição.
- **Editorial.** 720 registros na Bíblia, 90 pautas, 12 semanas e 60 roteiros com 32 referências distintas. Os 60 repetiram a fórmula de abertura e encerramento. Doze repetiram São Paulo indevidamente. Títulos prometeram quantidades não entregues. Alterar público, dor e promessa mudou 60 briefings e nenhum título, roteiro ou legenda. Criar regressões específicas além do compliance.

## 7. Princípios inegociáveis

- Preserve histórico, dados, usuários, configurações, projetos, arquivos autorizados, versões e aprovações válidas. Documente compatibilidade, migração e reversão.
- Nunca exponha credenciais, dados sensíveis ou segredos em código, logs, testes ou relatórios. Não use produção para testes destrutivos. Não envie dados privados a terceiros sem autorização.
- **CRECI só por comando explícito de André. Marca d’água exclusivamente em zona segura, nunca sobre o rosto.** Preserve família exata, texto exato quando escolhido, cor, CTA e identidade. Sugestões exigem confirmação.
- Calendário sem aprovação global. Fila apenas para preparação manual. Nenhuma publicação automática. A autorização individual pertence à versão exata.
- Proibidas garantias de crédito ou financiamento, invenção de métricas, depoimentos, vivências ou resultados e uso indevido de imagens.
- Sem autorização específica, nenhum gasto, crédito, plano, domínio, contratação, conexão social, alteração de produção, merge, deploy ou publicação. Registre dependências e continue com as partes seguras.

## 8. Visão de produto

AF Creative Studio é nome provisório. Preserve a marca atual até decisão explícita. Integre estratégia, inteligência editorial, direção criativa, design, imagens, audiovisual, memória pessoal, pesquisa de mercado, projetos, organização, CRM, desempenho e aprendizado responsável. A jornada começa com uma ideia e termina em uma peça revisada e exportável.

## 9. Pesquisa e benchmark

Consulte o [comparativo interno](COMPARATIVO-REFERENCIAS.md) e fontes públicas permitidas e atuais. Considere Dalea, Canva, Adobe Express, Photoshop, Figma, CapCut, Descript, After Effects, Runway, Predis, BestContent, Metricool, mLabs, Planable, Notion e HubSpot.

Compare jornada, automação, personalização, criatividade, edição, IA, organização, métricas, integrações, limitações e diferenciação. Cite fonte e data. Distinga verificação, inferência e lacuna. Respeite termos, licenças e direitos. Crie uma experiência original sem copiar interfaces, ativos, textos ou código proprietário.

## 10. Arquitetura de software

Priorize um monólito modular com migração incremental. Use a estrutura como mapa de responsabilidades. Mova arquivos apenas quando houver benefício comprovado.

```text
backend/
  api/ auth/ users/ projects/ brand/ strategy/ editorial/ creative/
  design/ rendering/ media/ video/ audio/ knowledge/ compliance/
  approvals/ analytics/ crm/ jobs/ database/ tests/
frontend/
  components/ layouts/ pages/ editor/ canvas/ timeline/ design-system/
  hooks/ services/ workers/ stores/ styles/ tests/
shared/
  contracts/ schemas/ types/
migrations/ docs/ tools/ tests/ evidencias/
```

## 11. Backend profissional

Avalie Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy ou psycopg, Alembic, PostgreSQL, OpenAPI, workers, cache e processamento assíncrono. Separe HTTP, negócio, persistência, validação, autorização, mídia, serviços externos, editorial, renderização e auditoria.

Defina contratos, entradas e saídas validadas, erros estruturados, identificação de requisições, paginação, filtros, cache, idempotência, concorrência, timeouts, repetição limitada com espera progressiva, cancelamento, limites de tamanho e logs sem dados privados. Preserve rotas antigas durante a migração. Meça o benefício de cada dependência.

## 12. Infraestrutura e confiabilidade

Abra a porta e registre o início antes de operações lentas. Preserve validações obrigatórias de segurança. Controle as inicializações demoradas.

Avalie /livez para processo vivo, /readyz para prontidão e /healthz para compatibilidade. Defina contratos para persistência e schema. Teste uma sonda compartilhada periódica com idade máxima explícita, bloqueio de resultado vencido, degradação após falha, recuperação e limites separados de conexão, consulta e espera HTTP. Evite acúmulo de threads e falso positivo.

Simule banco rápido, saudável em 350 ms, latência maior, indisponibilidade, DNS lento, conexão recusada, consulta bloqueada, partida fria, recuperação, concorrência e reinício sem banco real de produção. Registre latência, erros por operação, duração de geração e renderização, memória, fila, persistência e recuperação, sem segredos.

## 13. Banco de dados e persistência

Mantenha Neon enquanto adequado. Migre gradualmente, avaliando as entidades abaixo.

```text
users user_preferences brand_profiles brand_memory brand_examples brand_rules
creative_briefs creative_concepts content_projects content_versions
content_sources content_feedback design_documents design_layers
media_assets media_variants video_projects video_scenes audio_tracks
subtitle_tracks knowledge_documents knowledge_chunks approval_records
render_jobs crm_contacts crm_conversations commercial_events
performance_metrics audit_logs
```

Use integridade referencial, índices, unicidade, transações, migrações versionadas, concorrência otimista quando necessária, isolamento de testes, restauração comprovada e recuperação sem perda entre processos. Reserve JSONB para documentos flexíveis. Evite buscar o estado inteiro para operações pequenas.

No CRM, uma chave persistente por intenção deve recuperar o mesmo registro ao repetir um pedido cuja resposta se perdeu. Uma nova conversa legítima com a mesma pessoa continua permitida. Teste concorrência e repetição em processos distintos.

## 14. APIs versionadas

Proposta inicial sob `/api/v1`. Implemente somente operações reais, documentando permissões, limites, exemplos, respostas e erros. Não ofereça atalhos de publicação ou aprovação.

```text
GET    /session
GET    /dashboard
GET    /brand
PATCH  /brand
GET    /projects
POST   /projects
GET    /projects/{id}
PATCH  /projects/{id}
GET    /projects/{id}/versions
POST   /projects/{id}/versions
POST   /briefings
POST   /strategy/plan
POST   /creative/concepts
POST   /scripts/generate
POST   /scripts/refine
POST   /design/compose
POST   /design/variants
POST   /design/preview
POST   /design/validate
POST   /assets/analyze
POST   /video/transcribe
POST   /video/edit
POST   /video/preview
POST   /render
GET    /jobs/{id}
POST   /jobs/{id}/cancel
POST   /jobs/{id}/retry
POST   /review
POST   /approvals
GET    /analytics
POST   /feedback
GET    /crm/conversations
POST   /crm/conversations
```

## 15. Frontend moderno

Compare a base atual com React, TypeScript, Vite, CSS Modules, Radix UI, Zustand, TanStack Query, Konva.js ou Fabric.js, Motion, Web Workers, IndexedDB e PWA. Selecione apenas o necessário por manutenção, desempenho, compatibilidade e licença.

Separe apresentação e negócio. Implemente estado previsível, carregamento sob demanda, cache, atualizações parciais, recuperação, salvamento automático, navegação rápida e mensagens claras. Organize tarefas em Hoje, Criar, Projetos, Estratégia, Minha identidade, Biblioteca, Galeria, editores gráfico e de vídeo, Roteiros, Referências, Fila, CRM, Resultados, Configurações e Diagnóstico.

## 16. HTML5, CSS e Design System

Use HTML semântico, labels, foco visível, teclado, diálogos acessíveis, controles adequados e alternativas para Canvas e mídia. Adote WCAG 2.2 AA como referência.

Avalie variáveis CSS, Grid, Flexbox, container e media queries, clamp, tipografia fluida, aspect-ratio, object-fit, movimento reduzido, temas e estados. Centralize cores, fontes, pesos, tamanhos, entrelinhas, espaçamento entre letras, margens, raios, sombras, pontos de quebra, empilhamento, transições, animações e layout. Preserve hierarquia, respiro, contraste, ícones consistentes e identidade. Trate a interface e a renderização da arte como responsabilidades distintas.

## 17. Experiência do editor profissional

No desktop, coloque projeto, estado, histórico, prévia e exportação no topo. Biblioteca, textos, fotos, formas, marca e IA à esquerda. Canvas ao centro. Propriedades, camadas, efeitos e revisão à direita. Páginas, cenas ou timeline na base.

No celular, priorize canvas, menu contextual inferior, gestos de zoom, arrastar e selecionar, controles acessíveis, painéis deslizantes, prévia sem obstrução e recuperação de ajustes.

## 18. Motor gráfico profissional

Crie um documento por camadas, independente da biblioteca de edição quando possível.

```json
{
  "version": 1,
  "format": "instagram-portrait",
  "width": 1080,
  "height": 1350,
  "family": "familia-selecionada",
  "background": {},
  "layers": [],
  "safeZones": [],
  "protectedRegions": [],
  "assets": [],
  "typography": {},
  "brand": {},
  "metadata": {}
}
```

Suporte fundo, fotografia, vídeo, texto, forma, vetor, ícone, gradiente, máscara, textura, gráfico, CTA, assinatura, legenda e animação. Permita adicionar, remover, duplicar, agrupar, desagrupar, bloquear, ocultar, reordenar, alinhar, distribuir, redimensionar, rotacionar, recortar, mascarar, ajustar transparência, restaurar, desfazer e refazer.

Inclua guias, encaixe, réguas, grade, margens, áreas seguras, seleção múltipla, atalhos, coordenadas, proporção, substituição de fotos, estilos e componentes reutilizáveis. Preserve histórico não destrutivo e equivalência entre prévia e exportação.

## 19. Inteligência visual e visão computacional

Avalie MediaPipe, OpenCV, ONNX Runtime Web, segmentação local, regiões faciais, saliência, paleta, contraste, nitidez e orientação. Analise resolução, proporção, luminosidade, pessoas, espaço negativo, áreas ocupadas, assunto, recortes e composição.

Mantenha proteção manual e revisão visual. Não faça identificação biométrica. Nunca trate detecção incerta como garantia. Proteja rosto e elementos essenciais após qualquer transformação. Use faixa separada ou bloqueie quando não houver posição segura. Não altere características físicas sem autorização nem apresente ambientes ou atributos inventados como reais.

## 20. Motor de direção de arte

Preserve as famílias existentes. Desenvolva direções originais de editorial imobiliário, fotografia protagonista, documental, minimalismo sofisticado, tipografia de impacto, comparativo, infográfico, jornalístico, cinematográfico, conversa, arquitetônico, panorâmico, revista, prova social autorizada e perguntas e respostas.

Diferencie composição, enquadramento, escala, tipografia, hierarquia, ritmo, espaço, tratamento, cor, CTA e segurança. Recomende alternativas sem substituir a família escolhida em geração, edição, salvamento, recarga ou exportação.

## 21. Tipografia profissional

Use fontes licenciadas, variáveis quando compatíveis, kerning, tracking, entrelinha, peso, alinhamento, escala, comprimento e balanceamento de linhas, quebras semânticas, destaques, contraste e prevenção de colisões. Preserve todos os caracteres no modo exato. Se faltar espaço, ofereça ajustes explícitos e sugestões separadas. Nunca corte ou reescreva silenciosamente.

## 22. Qualidade e armazenamento de fotografias

Separe original, miniatura, prévia, versão processada, exportação, metadados, direitos e hash. Permita indicar o original local na exportação. Avise sobre resolução insuficiente. Não apresente miniatura ampliada como original. Preserve arquivos, carregamento progressivo e limite de 94 catalogados mais avatar, até 95. Evite pedidos duplicados. Avalie armazenamento compatível com S3 apenas sob autorização de custo e privacidade.

## 23. Motor de carrosséis

Defina objetivo, público, gancho, promessa, progressão, desenvolvimento, conclusão e CTA. Exemplo ajustável de sequência — gancho, identificação, contexto, explicação, exemplo, orientação e próximo passo. Cada página deve justificar sua existência.

Ofereça continuidade visual, panoramas, recortes coordenados, fotografia, alternância de densidade, gráficos, comparações, diagramas, checklists, progressão, numeração, reordenação por arrastar, duplicação e prévia por gesto. Exporte PNG, JPEG, ZIP ordenado e PDF quando necessário. Priorize 1080 × 1350 e permita outros formatos. Evite páginas redundantes ou vazias.

## 24. Motor de artes estáticas

Trabalhe uma ideia central com hierarquia, foto, tipografia, espaço negativo, texto conciso, legenda coerente e CTA apropriado. Ofereça alternativas fotográficas, tipográficas, educativas, comparativas, documentais e minimalistas com conceitos distintos. Valide 1080 × 1350, 1080 × 1080, 1080 × 1920, capas, Stories e formatos personalizados. Considere recortes e áreas ocupadas pelos controles de cada superfície.

## 25. Motor audiovisual profissional

Evolua o editor existente. Avalie WebCodecs, Canvas, OffscreenCanvas, WebGL, Web Audio API, MediaRecorder, FFmpeg, FFmpeg.wasm, Remotion após análise da licença, transcrição local e MediaPipe.

- **Montagem.** Importe vídeo, áudio e imagens. Ofereça timeline, trilhas, divisão, cortes, reordenação, zoom, recorte, enquadramento, velocidade, transições, quadros-chave, títulos, elementos gráficos, legendas, SRT/VTT, histórico e restauração.
- **Assistência.** Sugira cortes reversíveis de silêncios, pausas e repetições. Preserve respirações naturais. Transcreva português somente com suporte real. Permita editar por transcrição, escolher abertura, destacar palavras, sincronizar legendas, sugerir apoio e reenquadrar protegendo rostos.
- **Áudio.** Normalização, volume, redução de ruído quando disponível, entradas e saídas graduais, prioridade à voz, controle de faixas e detecção de saturação. Somente materiais autorizados e licenciados.
- **Saída.** Separe prévia leve da exportação. Priorize 1080 × 1920, 9:16, 30 FPS ajustáveis, bitrate configurável, WebM e MP4 H.264/AAC quando suportado. Decodifique o arquivo e valide codecs, duração e sincronização. Mostre progresso, cancelamento e recuperação. Não simule suporte nem use processamento pesado no servidor sem autorização.

## 26. Inteligência artificial e orquestração

Desenvolva uma camada independente de fornecedor para linguagem, modelos multimodais, embeddings, visão, transcrição, segmentação, classificação, recuperação, geração de imagens autorizada e avaliação editorial.

Organize adaptadores, registro de provedores, configuração central, geração de texto, análise visual, busca, planejamento, revisão editorial e de compliance, validação estruturada, consumo e alternativa local. Registre versão, motor utilizado, limites, custo, timeout e repetição limitada. Exija autorização antes de gastos ou transferência de material privado.

Informe se a saída veio de regras locais, modelo local ou integração externa autorizada. Identifique indisponibilidade e alternativas. Não atribua capacidades de IA a uma montagem determinística.

## 27. Inteligência criativa multietapas

1. **Estratégia.** Defina objetivo, público, jornada, dor, desejo, objeção, intenção e resultado esperado.
2. **Pesquisa.** Recupere Bíblia, marca, documentos, fontes, referências autorizadas, histórico, aprendizados e informações comerciais permitidas.
3. **Conceito.** Proponha caminhos por curiosidade, comparação, educação, objeção, bastidor, pergunta, demonstração, orientação, opinião ou história real autorizada.
4. **Redação.** Adapte a entrega a Reel, carrossel, estático, Story, legenda, teleprompter ou atendimento.
5. **Direção de arte.** Escolha fotografia, composição, enquadramento, tipografia, destaques, cor, elementos, CTA e ritmo.
6. **Revisão.** Confira coerência, clareza, originalidade, utilidade, naturalidade, entrega do título, público, qualidade gráfica, compliance, fontes e segurança.
7. **Apresentação.** Exiba prévia, conceito, público, justificativa objetiva, fontes, pendências, sugestões, alternativas e versões.
8. **Aprovação.** Reserve a decisão individual ao André. Não transfira a aprovação para alterações ou peças derivadas.

## 28. Motor de memória pessoal

Mantenha cinco memórias persistentes, editáveis e revogáveis.

| Memória | Conteúdo |
|---|---|
| Identidade | Nome, atuação, região, especialidade, valores, posicionamento, público e diferenciais |
| Verbal | Fala, vocabulário, expressões, ritmo, exemplos aprovados e rejeitados, motivos, proibições e bordões |
| Visual | Fotos autorizadas, cores, tipografia, direções, enquadramentos, tratamento e preferências |
| Comercial | Objeções, dúvidas anonimizadas, necessidades, etapas, temas e informações autorizadas |
| Desempenho | Publicações manuais, dados importados, conversas, oportunidades, visitas, conversões comprovadas e aprendizados |

Aprenda com aprovação e correção explícitas. Registre origem e data. Permita editar e esquecer aprendizados. Não assimile automaticamente toda saída gerada. Separe testes e dados reais. Não invente traços pessoais nem use dados privados sem permissão.

## 29. Bíblia editorial e RAG

Audite registros, duplicidades, validade, referências e lacunas. Classifique por tema, público, intenção, etapa comercial, formato, território e risco de desatualização. Preserve o acervo histórico.

Compare busca textual e filtros com PostgreSQL Full Text Search, busca semântica local, embeddings, pgvector quando disponível e autorizado, recuperação híbrida e ordenação por relevância. Recupere material antes de escrever. Evite depender exclusivamente de IDs fixos.

Para regras habitacionais, taxas, subsídios, preços, documentação, renda e condições comerciais, registre fonte, documento, trecho, data, vigência, aplicabilidade e limites. Remova ou encaminhe para validação qualquer alegação sem evidência suficiente.

## 30. Conteúdo natural, autoral e sem aparência genérica de IA

Crie algo que André tenha interesse em dizer e possa defender perante um cliente. Evite fórmulas automáticas como “Hoje vamos falar sobre”, “Hoje o assunto é”, “Você sabia que”, “Realize o sonho da casa própria”, “Não perca essa oportunidade”, “Descubra o segredo”, “Transforme sua vida”, “Seu futuro começa agora” e “Que dúvida sobre esse assunto ficou para você?”.

Prefira situações concretas, vocabulário cotidiano, perguntas específicas, ritmo falado, exemplos, explicações simples, observações autorizadas, opiniões validadas, detalhes e decisões reais. Leia em voz alta. Corte frases vazias. Evite sensacionalismo, falsa urgência e escassez artificial. Não atribua experiências, falas, opiniões ou conhecimentos inexistentes.

**Exemplo de orçamento.** Em lugar de “Realizar o sonho da casa própria exige planejamento financeiro”, experimente a seguinte abordagem.

> A parcela cabe no seu bolso. Agora coloca na mesma conta o condomínio, o transporte e os outros gastos que você vai ter depois da mudança. Ainda sobra dinheiro no fim do mês?

**Exemplo de localização.** Para substituir uma introdução genérica sobre escolher o bairro, teste esta abertura.

> Você está comparando dois apartamentos. Um fica mais perto do metrô. Mas qual dos dois faz você chegar em casa mais cedo?

Os exemplos demonstram uma direção verbal a validar. Não são citações de André.

## 31. Motor antirrepetição

Compare texto, sentido, estrutura, abertura, fechamento, CTA, exemplos, imagens, composição, argumentos, promessas, famílias e formatos em janelas configuráveis. Separe continuidade estratégica de repetição improdutiva. Rejeite mera troca de sinônimos como nova ideia.

Uma pauta de primeiro imóvel pode explorar organização financeira, escolha do bairro, deslocamento, documentos, comparação de unidades, custos pós-mudança ou perguntas antes da visita. Mostre qual decisão nova cada proposta esclarece.

## 32. Criação multimodal

Aceite texto, áudio, vídeo, foto, PDF, URL autorizada, CSV, JSON, documentos, perguntas, referências visuais e dúvidas anonimizadas. Respeite direitos e processamento local contratado para cada formato.

A partir de “Quero explicar como uma pessoa que trabalha por conta própria pode começar a organizar a compra de um apartamento”, prepare quando pertinente conceito de Reel, roteiro falado, plano de gravação, teleprompter, capa, carrossel, estático, Stories, legenda, chamada, material e acompanhamento comercial. Cada saída deve agregar valor próprio. Evite variações sem propósito.

## 33. Motor de conversão

Registre por versão público, necessidade, estágio, intenção, gancho, benefício, objeção, prova disponível, ação seguinte, CTA, canal e hipótese de desempenho.

Relacione descoberta, identificação, interesse, educação, consideração, confiança, conversa, qualificação, visita, proposta, venda, relacionamento e indicação. Recomende conteúdo específico para o estágio. Não garanta conversão nem invente resultados.

## 34. CRM e inteligência comercial

Preserve cadastro, origem, campanha, conteúdo e versão, palavra-chave, canal, etapa, interesse, histórico, observações, próxima ação, visitas, propostas, resultado e motivo de perda. Separe atribuição comprovada, declarada, provável e desconhecida. Nunca apresente probabilidade como fato.

Garanta idempotência, deduplicação, isolamento de testes, minimização, proteção, retenção e exclusão responsáveis. Não envie comunicações automáticas sem autorização.

## 35. Analytics e aprendizado

Meça alcance, impressões, retenção, tempo assistido, conclusão, salvamentos, compartilhamentos, comentários, visitas ao perfil, conversas, leads qualificados, visitas realizadas, propostas, vendas, tempo de criação e revisão, taxa de aprovação e aproveitamento.

Use somente dados reais disponíveis e autorizados. Mostre período, contagem e denominador. Quando a amostra for insuficiente, diga isso e não invente tendências, percentuais ou conversão. Separe hipóteses de evidências ao relacionar temas, ganchos, duração, formato, visual, linguagem, CTA, público e estágio.

## 36. MCP e expansão de integrações

Avalie ferramentas locais seguras como `brand.read`, `strategy.read`, `knowledge.search`, `content.list`, `content.analyze`, `content.draft`, `content.review`, `design.preview`, `project.read`, `project.draft`, `analytics.summary` e `compliance.check`.

Defina escopo, privilégios mínimos, tamanho máximo, validação de entrada e isolamento. Confirme antes de gravar rascunho. Proíba credenciais expostas, dados privados não autorizados, publicação, compra, deploy e contorno de aprovação. Prepare contratos futuros sem ativar integrações.

## 37. Controle de qualidade editorial e visual

Calcule as avaliações separadamente. Cada coluna soma 100 pontos.

| Editorial | Peso | Visual | Peso |
|---|---:|---|---:|
| Autenticidade | 20 | Hierarquia | 15 |
| Utilidade | 15 | Tipografia | 15 |
| Gancho | 10 | Composição | 15 |
| Coerência entre título e conteúdo | 15 | Fotografia | 15 |
| Originalidade | 10 | Contraste | 10 |
| Adequação ao público | 10 | Respiro | 10 |
| Naturalidade | 10 | Legibilidade mobile | 10 |
| CTA | 10 | Identidade | 5 |
| — | — | Acabamento | 5 |

**Metas propostas** — 90/100 editorial, 90/100 visual e 85/100 de diversidade visual. Descreva método, amostra, resultados por peça e média. Não dê pontos sem verificar. Identifique avaliação humana, estimativa de modelo e medição objetiva. Não invente preferência de André.

Independentemente da nota, bloqueie falsidade, engano, violação de direitos, marca sobre rosto, CRECI sem comando, aprovação ausente quando obrigatória, texto essencial cortado, arquivo inválido, alteração indevida de identidade e contradição entre título e conteúdo.

## 38. Calibração criativa obrigatória

Cruze ao menos 12 temas com Reel, carrossel, estático e Story. Entregue **48 propostas editoriais ou mais**.

1. Primeiro imóvel
2. Organização financeira
3. FGTS
4. Minha Casa, Minha Vida
5. Renda variável
6. Escolha do bairro
7. Documentação
8. Transporte e mobilidade
9. Imóvel pronto ou na planta
10. Visita ao imóvel
11. Custos após a compra
12. Simulação e análise de crédito

Renderize amostra representativa de famílias, fotografias e complexidades com material autorizado, próprio ou sintético identificado. Avalie repetição, linguagem, públicos, clareza, utilidade, coerência, direção, leitura, originalidade, acessibilidade, aplicabilidade e identidade. Não atribua imóveis, experiências ou resultados fictícios ao André.

## 39. Testes de personalização

Compare o mesmo tema para quem mora de aluguel, profissional autônomo, pessoa com renda variável, comprador do primeiro imóvel, comprador preocupado com localização e comprador preocupado com documentação.

Verifique mudança efetiva em gancho, linguagem, exemplo, argumento, explicação, CTA, orientação, roteiro e legenda. Crie regressão que detecte alterações apenas no briefing. Registre o que permaneceu igual e por quê.

## 40. Desempenho e escalabilidade

Estabeleça a linha de base de tamanho do pacote, requisições, carregamento, APIs, memória, renderização, geração, banco, projetos, mídia e experiência mobile. Registre ambiente, método, dispositivo, rede e limitações.

| Indicador | Referência proposta |
|---|---:|
| LCP | Até 2,5 s |
| INP | Até 200 ms |
| CLS | Até 0,1 |
| Erros de console nos fluxos principais | Zero |
| Perdas de dados nos testes | Zero |
| Duplicações por reenvio | Zero |
| Alterações silenciosas | Zero |

Separe laboratório e métricas de campo. Simule crescimento com dados sintéticos e carga local controlada. Não execute testes de carga em produção.

## 41. Testes obrigatórios

Execute a suíte completa antes e depois de cada etapa. Inclua lint, verificação de tipos e build quando disponíveis.

- **Servidor.** Persistência, autorização, sessões, CSRF, lentidão e indisponibilidade, recuperação, concorrência, idempotência, migrações, backup, restauração, aprovação, versões e derivadas.
- **Interface.** Navegação, formulários, salvamento, prévia, restauração, atualização parcial, recarga, erro, duplo clique, acessibilidade e responsividade.
- **Arte.** Camadas, posição, zoom, cor e CTA livres, texto e família exatos, contraste, exportação, nitidez, proteção, assinatura, persistência, desfazer e refazer.
- **Vídeo.** Importação, transcrição suportada, legendas, SRT/VTT, cortes reversíveis, áudio, sincronização, codecs, reprodução do arquivo exportado e persistência.
- **IA.** Personalização, originalidade, antirrepetição, memória, proibições, fontes, limites, falha do fornecedor, alternativa local, validação e identificação do motor.
- **Telas.** 320, 360, 375, 390, 412, 430, 768, 1024, 1366, 1440 e 1920 px. Teste Chromium, Firefox, WebKit e aparelhos físicos autorizados quando disponíveis. Não declare compatibilidade sem teste.

## 42. Roadmap de execução

| Rodada | Branch sugerida sob `engenharia/` | Escopo e prova de entrega |
|---|---|---|
| 10 | `andre-r10-estabilidade` | Conferir PR #6, divergências, saúde, latência, recuperação, idempotência, restrições herdadas, backup e observabilidade. Reproduzir e corrigir falhas, demonstrar recuperação sem perda e executar a suíte completa. Produção apenas em leitura autorizada. |
| 11 | `andre-r11-arquitetura` | Modularizar backend, contratos, validação, persistência, migração, paginação, cache, histórico, tarefas assíncronas e projetos. Provar compatibilidade e reversão. |
| 12 | `andre-r12-frontend` | Componentes, sistema visual, painel, navegação, estados, acessibilidade, desempenho, carregamento sob demanda e estúdio. Comparar jornadas mobile. |
| 13 | `andre-r13-motor-grafico` | Documento estruturado, camadas, Canvas, tipografia, histórico, máscaras, originais, exportação e zonas seguras. Conferir fidelidade de pixels. |
| 14 | `andre-r14-inteligencia` | Memória, personalização, recuperação da Bíblia, motor criativo, IA, revisão, antirrepetição e fontes. Comparar novamente os 60 roteiros e a naturalidade. |
| 15 | `andre-r15-direcao-arte` | Direções, estáticos, carrosséis, Stories, capas, variações genuínas e exportação organizada. Apresentar a matriz de calibração. |
| 16 | `andre-r16-audiovisual` | Timeline, transcrição, enquadramento, legendas, áudio, animação, prévia leve e Full HD suportado. Validar a reprodução. |
| 17 | `andre-r17-multimodal` | Visão, referências, regiões protegidas, imagens e campanhas com materiais autorizados. Demonstrar integração entre texto, foto, áudio e vídeo. |
| 18 | `andre-r18-comercial` | CRM, origem, funil, oportunidades, métricas e isolamento. Demonstrar vínculo real entre versão e atendimento de ensaio. |
| 19 | `andre-r19-aprendizado` | Feedback, preferências, aprovações, desempenho, recomendações e comparação editorial cega com resultados reais. |
| 20 | `andre-r20-homologacao` | Auditoria, regressão, escala local, segurança defensiva, acessibilidade, experiência, desempenho, calibração, documentos, custos, dependências, recuperação e plano futuro de implantação. |

## 43. Estratégia de Git e entrega

Confirme a base antes de editar. Use branches específicas e os nomes da seção 42 quando adequados. Para dependências ainda fora da main, documente a cadeia e o destino real. Não confunda merge intermediário com integração à main.

Registre base, head, dependências, commits, diff, provas, testes, riscos, migrações, limites e reversão em cada PR. Evite duplicação e não sobrescreva trabalho válido. **PRs sempre em rascunho. Sem merge, deploy ou force-push destrutivo.**

## 44. Documentação obrigatória

Mantenha documentação viva em docs/. Atualize o que já existir e crie os documentos necessários conforme cada entrega. Diferencie proposta, implementação e validação.

```text
AUDITORIA-COMPLETA.md              HISTORICO-DO-PRODUTO.md
ARQUITETURA-ATUAL.md               ARQUITETURA-ALVO.md
ROADMAP-AF-CREATIVE-STUDIO.md      DESIGN-SYSTEM.md
MOTOR-GRAFICO.md                   MOTOR-AUDIOVISUAL.md
INTELIGENCIA-EDITORIAL.md          MEMORIA-DE-MARCA.md
BIBLIA-E-CONHECIMENTO.md           APIS.md
BANCO-E-MIGRACOES.md               SEGURANCA-E-PRIVACIDADE.md
INFRAESTRUTURA.md                  BACKUP-E-RECUPERACAO.md
QA-EDITORIAL.md                    QA-VISUAL.md
TESTES-E-EVIDENCIAS.md             CUSTOS-E-DEPENDENCIAS.md
LIMITACOES-REAIS.md
```

## 45. Regras de execução autônoma

Investigue primeiro, corrija a causa e reutilize componentes maduros. Evite refatorações cosméticas, pedidos repetidos de permissão e pausas para decisões técnicas reversíveis. Quando houver implementação segura autorizada, prossiga além do plano.

Não esconda erros, reduza testes ou enfraqueça critérios para atingir metas. Não troque funções por demonstrações, simulações por provas de produção ou dados sintéticos por resultados reais. Não apague dados para passar em testes. Não declare pronto trabalho incompleto.

Diante de bloqueio, identifique causa, tente outra abordagem permitida, registre impacto, continue tarefas independentes e explique precisamente o que depende de André.

## 46. Critérios de conclusão

Uma função concluída está integrada, validada no servidor quando necessário, persistida, recuperável após recarga, coberta por testes e verificada no fluxo real dos ambientes declarados. Trate erros, documente limitações, preserve segurança, compliance e regressões, inclua provas visuais e demonstre uma entrega utilizável.

Avalie também coerência, clareza, originalidade, utilidade, qualidade visual, personalização, formato, identidade e hipótese comercial fundamentada. Não declare conversão sem evidência.

## 47. Formato obrigatório do relatório de cada rodada

1. **Resumo executivo** — problema, intervenção e resultado observado.
2. **Git** — repositório, base, branch, head inicial e final, commits e link do PR draft.
3. **Diagnóstico** — achados, causas, impactos e provas.
4. **Implementações** — tabela com funcionalidade, estado anterior, alteração e resultado. Liste arquivos e finalidade.
5. **Testes** — comandos, ambiente e tabela por suíte com casos, aprovados, falhas e ignorados, incluindo justificativas.
6. **Validação funcional** — desktop, mobile, navegadores, persistência, exportação, recuperação e integração.
7. **Evidências** — capturas, imagens, arquivos finais, vídeos de teste, medições e relatórios.
8. **Qualidade** — QA editorial e visual, diversidade, personalização, critérios cumpridos e pendentes.
9. **Segurança** — dados, autorização, compliance, CRECI, marca d’água, calendário e aprovação.
10. **Limitações e dependências** — itens parciais, indisponíveis ou não testados, custos, serviços, permissões, infraestrutura e decisões do André.
11. **Próxima etapa** — ação prioritária e motivo.

## 48. Ordem final de execução

Quando André solicitar a execução deste plano, comece pela auditoria e rodada 10. Confirme main, PR #6 e branches relacionadas. Leia histórico, documentação e testes. Reproduza falhas, estabeleça a linha de base e implemente correções seguras com regressões.

Avance nas etapas autorizadas e independentes após entregas verificáveis. Ajuste a ordem somente com justificativa técnica documentada e benefício claro. Pare apenas os pontos que exigem acesso, investimento, publicação, produção, autorização ou decisão relevante do proprietário. Continue o restante permitido.

## 49. Objetivo final do produto

Use a jornada abaixo como teste de aceitação integrado.

> Quero criar uma campanha para pessoas que trabalham por conta própria, moram de aluguel e querem entender como começar a comprar o primeiro apartamento em São Paulo.

Prepare público, estratégia, dúvidas, pesquisa autorizada, conceitos, ganchos, roteiros, gravação, teleprompter, direção fotográfica, seleção de imagens, capas, carrosséis, estáticos, Stories, legendas, vídeos editáveis, chamadas e materiais comerciais.

Demonstre conferência de fontes, revisão de compliance, avaliações visual e editorial, prévia, aprovação individual e exportação. Após utilização real autorizada, acompanhe os resultados comprovados e use os aprendizados na próxima criação.

Preserve autonomia, identidade e credibilidade de André. Reduza tarefas operacionais para liberar tempo para relacionamento, visitas, atendimento e vendas.

## 50. Autorização e limites finais

**Quando o trabalho correspondente for solicitado**, o escopo inclui auditoria, pesquisa permitida, planejamento, desenvolvimento local incremental, branches, testes, correções, documentação, evidências, commits e PRs em rascunho.

**Não autoriza** merge, deploy, gastos, compras, contratação de APIs, alteração de produção ou credenciais, conexão social, publicação, aprovação global do calendário, uso indevido de dados pessoais, descarte de trabalho ou reescrita destrutiva do histórico.

Respeite esses limites em todas as rodadas. Entregue resultados verificáveis.

---

**Fim do prompt mestre.**
