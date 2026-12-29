# Plataforma de Conteúdo André Fernandes

Ferramenta pessoal do Andre. Nada publica, nada envia, nada gasta.
Publicação só manual, com aprovação dele.

## Login Google

Acesso somente com Gmail autorizado. Não existe senha própria da plataforma.
O login acontece na tela do Google; a plataforma recebe o código OAuth, troca
no endpoint do Google, confere state, nonce, e-mail verificado e a lista
`EMAILS_AUTORIZADOS`, e cria sessão própria protegida.

Variáveis obrigatórias em produção, configuradas no Render sem valor em chat
ou código:

- `PLATAFORMA_SEGREDO`: segredo forte, mínimo de 32 caracteres.
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`: exatamente
  `https://plataforma.andrefernandescorretor.com.br/auth/google/callback`
- `EMAILS_AUTORIZADOS`: Gmail autorizado; mais de um separado por vírgula.
- `PUBLIC_HOST`: `plataforma.andrefernandescorretor.com.br`
- `AMBIENTE`: `producao`
- `DATABASE_URL`: obrigatória em produção, URL do Postgres (Neon Free em produção).

No Google Cloud, criar projeto, tela de consentimento OAuth e credencial de
aplicativo da Web com o redirect acima. Client ID e secret vão direto no
ambiente seguro do Render.

Sem OAuth/segredo, produção não sobe e o erro lista só nomes faltantes.
Sem `DATABASE_URL` Postgres válida, sobe somente degradada: aviso visível,
`/healthz` 503, escrita e exportação bloqueadas, sem fallback SQLite.
`PLATAFORMA_SENHA` não é usada e pode ser removida do Render.

## Rodar local para teste

Use credenciais OAuth de teste e redirect local cadastrado no Google, ou rode
os testes com mocks:

```bash
python3 -m unittest discover -s tests -v
```

## Persistência P0

- Produção exige Postgres via `DATABASE_URL`; URL inválida, ausente ou banco
  inacessível gera modo degradado fail-closed.
- `/healthz` só retorna `persistencia: postgres` após conectar e confirmar
  schema. Sem banco: HTTP 503, `persistencia: indisponivel` e
  `infraestrutura_pendente: true`.
- Schema idempotente versão 3: `estado`, `schema_migrations`, `audit_logs`, `ativos` (miniatura WebP privada + metadados).
- SQLite é somente desenvolvimento/teste local fora de produção.
- Aprovação registra e-mail autorizado, data, versão e hash do conteúdo.
  Exportação só libera peça aprovada com autoria e hash.
- Backup lógico privado, sem imprimir URL/segredo:

```bash
python tools/backup_estado.py exportar backup-privado.json
python tools/backup_estado.py restaurar backup-privado.json --confirmar-restauracao
```

Arquivo de backup fica fora do Git e de chat.

## P0.1 backup isolado e ativos

- Backup v2 com checksum SHA-256: estado, metadados dos ativos e miniaturas
  WebP em base64 (arquivo privado). Checksum adulterado recusa restauração.
- Prova isolada sem tocar produção (produção só é lida):
  `python tools/backup_estado.py provar-isolado`
- Ativo autorizado: miniatura WebP de até 480px no Postgres privado, rota
  autenticada `/api/ativos/<id>/miniatura.webp`, anônimo recebe 401.
  Original nunca entra no repositório público nem no banco. Limite de 20
  ativos; banco não é depósito indiscriminado.
- Sincronizar um ativo no ambiente seguro:
  `python tools/sincronizar_ativo.py foto.png --nome "..." --categoria familia-exata --direitos-confirmados`
  ou pelo formulário em Imagens, já logado.

## P1 experiência

Design carvão `#202722`, papel `#F4F4F1`, branco, sálvia `#E2E7D9`, âmbar
`#E7B746`; Inter/Geist operacional, Anton/Barlow Condensed editorial; sidebar
232px recolhível, navegação inferior no celular, foco visível, estados de
carregando/vazio/erro. Hoje mostra a prioridade da primeira peça completa e
métricas com travessão quando não há medição. Biblioteca busca/filtra/pagina
a Bíblia 720. Calendário é planejamento, nunca aprovação.

## P2 estúdio e compliance

Fluxo persistido: briefing, estratégia, referências, roteiro/páginas, ativos
vinculados, arte determinística SVG 1080x1350 por página, copy, pós-post,
compliance bloqueante no backend, versionamento com histórico e restauração,
aprovação com autoria/data/hash e exportação só de peça aprovada.
Peça de validação P2-001: carrossel de 6 páginas "Comprar um apê começa antes
da visita", CTA SIMULAR, sem número financeiro, imóvel ou promessa; nasce em
rascunho com exportação bloqueada. Botão em Hoje/Criar carrega a peça.

## Interface P1

Dez áreas: Hoje, Criar, Calendário, Biblioteca, Imagens, Conversas,
Agência 360, Resultados, Marca e Compliance.

## Conteúdo

- `data/agencia360.json`: esteira de 90 dias, Bíblia 2027 presencial e
  faceless, calendário 4 a 10/01/2027 e galeria por referência de nome de
  arquivo. Nenhuma imagem privada de referência de terceiro entra no pacote.
- Regras vigentes e conflitos aparecem na tela inicial da plataforma.

## Pendências P1/P2 corrigidas localmente

- Prova isolada exposta em Compliance: `POST /api/backup/provar-isolado`
  exige login Google autorizado, CSRF e confirmação. Exporta em memória,
  restaura em banco temporário, confere peças/ativos/miniaturas e registra
  só o status da última prova. Não gera download, não expõe segredo e não
  sobrescreve produção.
- Miniatura real tem rota conhecida `/api/ativos/<id>/miniatura.webp`;
  anônimo recebe 401 em teste automatizado. Placeholder catalogado usa
  `/api/imagens/<indice>/miniatura.svg`, também só com login.
- Galeria em lote autenticado: selecionar até 94 arquivos em Imagens; envio
  em lotes pequenos com progresso e erro por arquivo. Servidor aceita até
  4 itens por requisição, descarta originais e grava só WebP privado de até
  480px/120 KB. Limite total seguro: 94 ativos e 12 MB no Neon Free.
  Dry-run local dos 94 originais autorizados: 94 ok, 0 erro, 1.934.098 bytes.
- Ferramenta equivalente no ambiente seguro:
  `python tools/sincronizar_galeria.py --raiz /caminho/privado --direitos-confirmados`
  ou `--dry-run` para conferir sem gravar.
- Auditoria visual local em `../auditoria-visual-p1-p2/`: 20 screenshots
  360/390/430/1280/1440, sem rolagem horizontal; navegação inferior mobile é
  rolável de propósito. Fixture local não prova produção.
- P2-001 com arte campeã determinística: diagonal, cor livre por página,
  título condensado gigante, um fato por página, progresso discreto e CTA
  SIMULAR só no fechamento. Sem nome, CRECI, assinatura, número ou promessa.
  Detalhe mostra as 6 páginas e checklist de qualidade; exportação em
  rascunho segue bloqueada.

## P3 CRM privado, P4 calendário, P5 resultados

- **P3 Conversas (CRM privado):** origem com publicação/palavra-chave/canal e
  atribuição comprovada só com publicação identificada; qualificação por faixa
  de renda, FGTS, região, prazo e status de documentos; etapas recepção →
  qualificação → simulação → seleção → visita agendada/realizada → proposta →
  negociação → venda → pós-venda → indicação/perdido; próxima ação, retorno,
  visita, proposta, motivo de perda, indicação e histórico com ator/data.
  Busca e filtros por etapa/origem/teste. Dados mínimos: CPF, documento
  completo, conta ou comprovante são recusados no backend. Sem WhatsApp
  automático. Conversa de teste nasce fictícia, marcada e fora dos indicadores.
  Endpoints autenticados: `GET/POST /api/conversas`, `POST /api/conversas/teste`,
  `POST /api/conversas/atualizar`.
- **P4 Calendário:** estoque da Bíblia, planejamento, aprovação e publicação
  distintos. Estados planejado, rascunho, produção, revisão, bloqueado,
  aguardando aprovação, aprovado, exportado e publicado; filtros por
  fase/formato/status/busca; reprogramar data, pendências por item e conflitos
  de mesma data/fora da janela. Aprovado/exportado/publicado derivam da peça,
  nunca de clique no calendário; `POST /api/calendario/aprovar` é recusado e o
  calendário real segue **não aprovado**. Exportação só de versão aprovada pelo
  Andre, com manifesto (versão, autoria, data, hash, ativos, fontes/premissas,
  marca d'água em zona segura e CRECI só por comando explícito, nunca automático).
- **P5 Resultados:** só registros existentes. Ausência de registro é traço,
  não zero; testes e duplicidades excluídos e contados; origem desconhecida
  sem atribuição; perda com motivos; presencial x faceless e taxas só com
  amostra mínima de 10 conversas reais; recomendação sempre com evidência e
  limite, sem alterar calendário nem gasto. `GET /api/resultados` autenticado.

## Correções de fechamento (clique, Paulista, lote retomável, mobile)

- Botões críticos com proteção de clique duplicado: durante a ação ficam
  `disabled`, `aria-busy`, com spinner e rótulo de progresso (Criando teste
  CRM…, Provando backup…, Exportando…, Aprovando…, Salvando…). Vale para
  P2-001, peça/conversa de teste, backup, aprovar/voltar rascunho, exportar,
  restaurar versão, usar calendário/Bíblia, sair e formulários de peça,
  calendário, conversa, CRM e lote da galeria.
- Teste CRM idempotente no servidor: clique duplicado ou outra aba não cria
  segundo teste; `POST /api/conversas/teste` devolve `duplicado_evitado`.
- Fundo Avenida Paulista reconhecível em SVG próprio (login e hero de Hoje):
  MASP vermelho suspenso sobre pilotis, antena treliçada, torres com janelas,
  faixa da avenida com faixas de pedestre e ônibus. Sem foto, ativo, texto ou
  identidade de terceiro.
- Galeria lote até 94 retomável: checkpoint no navegador guarda só nome,
  tamanho e status por arquivo, nunca o original. Interrompeu, selecione os
  mesmos arquivos e retome só pendentes/erros; já sincronizado no servidor é
  pulado sem reenviar. Resumo com sincronizados/erros/pendentes, erro por
  arquivo e botão Limpar checkpoint. Servidor segue descartando originais e
  gravando só WebP privado de até 480px.
- Prova mobile local em `../auditoria-visual-fechamento/`: Hoje, Conversas,
  Imagens e Login em 360/390/430, 12 screenshots, sem rolagem horizontal.

## Oficina P6–P8 (PR #1 Codex integrado localmente)

- Integração local do PR #1 `engenharia/andre-p6-p8` (commits `5c7fdfa` e
  `4b9c054`, rodada 2) sobre as correções de fechamento, sem push/deploy.
  Aba Oficina: memória de marca, plano da semana em 30 min com 3 rascunhos
  editáveis (um por etapa do funil), referências importáveis (.txt ou
  coladas) com leitura e sugestão separada sob compliance, análise local de
  luminosidade PNG/JPEG, revisão de bio, prévia local de corte de vídeo com
  marcação início/fim e fila manual ordenada por bloqueios/revisão/aprovadas.
  `carrossel.py`: 8 modelos originais novos (capa, lista, mito, passos,
  comparar, prova, bastidores, convite) além de Guia/Pergunta, SVG 1080×1350,
  kit de marca (3 cores, tamanho, entrelinha, alinhamento, contraste,
  posição), texto exato independente e cópia dos ajustes por peça; marca
  d'água @Afernandescorretor em faixa de assinatura separada (zona segura,
  nunca sobre rosto) e CRECI só com `creci_na_peca` por comando explícito.
  `oficina.py` determinístico, `mcp_oficina.py` MCP local isolado sem banco,
  detalhe em `docs/MISSAO-P6-P8.md`.
- Formulários da Oficina usam a mesma proteção de clique duplicado
  (`protegerFormulario`); servidor devolve 409 para plano repetido.
- Calendário segue não aprovado; rascunhos da Oficina nascem sem data,
  exportação só após aprovação individual do Andre. Marca d'água em zona
  segura e CRECI só por comando explícito preservados.
- Prova mobile da Oficina em `../auditoria-visual-oficina/` (rodada 1) e
  `../auditoria-visual-oficina-r2/` (rodada 2): Oficina e Criar/templates em
  360/390/430, sem rolagem horizontal; 70 testes locais OK.

## Rodada 3 Codex (1e46d73) integrada localmente

- Auditoria independente do Codex sobre `1a64861` (head local integrado),
  correções em `1e46d73`, mescladas localmente em 3 vias sem conflito:
  `app.py`, `static/app.js`, `tests/test_correcoes_fechamento.py` e novo
  `tools/auditoria_rodada3.py` (auditoria funcional Chromium/Playwright,
  fora da suíte unitária).
- Exportação: removida a segunda barreira que recusava o botão Exportar
  recém-desabilitado pela própria proteção de clique duplicado; exportar
  volta a gerar um POST e um download, com proteção enquanto pendente.
- Concorrência: `App._escrita` (Lock) serializa leitura/alteração/gravação
  do estado entre threads HTTP do mesmo processo; chave repetida devolve
  `duplicado_evitado` e chaves distintas não se sobrescrevem. Não coordena
  réplicas/processos múltiplos.
- Galeria retomável reforçada: servidor prevalece sobre checkpoint antigo;
  só pula arquivo idêntico (SHA-256 do original confere com
  `original_sha256` salvo); mesmo nome com conteúdo diferente vira erro de
  conflito sem sobrescrever; nomes distintos até 180 caracteres sem
  diferenciar maiúsculas; par inteiro inválido devolve diagnóstico por
  arquivo (HTTP 400 estruturado tratado no cliente); `retomada: true`
  bloqueia sobrescrita no servidor.
- Marca d'água @Afernandescorretor em faixa de assinatura (y 1180–1250)
  nos 10 modelos, sem camada de foto/rosto; CRECI ausente por padrão e só
  por comando explícito. Calendário segue não aprovado, sem agendador.
- Testes locais: **73 OK** (70 + 3 novos: concorrência, retomada sem
  sobrescrita, assinatura/arte dos 10 modelos). O Codex reportou 97
  aprovados/98 descobertos/1 ignorado porque o repositório tem 3 módulos
  de teste que não estão neste pacote local (`test_groq_mock` 3,
  `test_plataforma` 13, `test_travas` 9 = 25; 73 + 25 = 98, com 1 skip da
  skill fora do pacote). Sem push/deploy/gasto/publicação.

## Rodada 4 Codex PR #2 (28fa446) integrada localmente

- Branch `engenharia/andre-r4-local` sobre main `6a1a32e`, merge de 3 vias
  sem conflito (pacote local idêntico à base nos 7 arquivos modificados).
  Novos: `static/local.js`, `tests/local.test.js`, `docs/RODADA-4.md`,
  `tools/auditoria_rodada4.py`. A captura binária
  `evidencias/video-r4-mobile.png` do PR não entrou no pacote de deploy;
  prova visual local em `../auditoria-visual-video-perfil-r4/`.
- Aba **Vídeo e perfil** 100% no navegador: detecção de silêncios com
  aceitar/recusar/restaurar, legendas PT editáveis (texto/tempos/estilo/
  posição), título/número/assinatura em faixas fora da imagem mesmo com
  zoom, exportação local vertical 540×960 em tempo real. Sem upload,
  sem CRECI automático, marca d'água fora do quadro do vídeo.
- Perfil importado CSV/JSON permanece no aparelho; médias excluem
  ausentes e preservam zeros; interpretações separadas dos dados, sem
  previsão de resultados.
- Memória de marca persistente ganha pilares, proibições e exemplos
  bons/ruins, com verificação na geração e revisão da Oficina.
- Testes locais: **76 Python OK** (73 + 3) e **8 JavaScript OK**
  (`node --test tests/local.test.js`); `node --check` app/local e
  `py_compile` OK. Codex reportou 100 aprovados/101/1 ignorado
  (76 + 25 módulos só do repositório = 101).
- Screenshots Vídeo e perfil 360/390/430 sem rolagem horizontal em
  `../auditoria-visual-video-perfil-r4/` (fixture com estado real de
  servidor local SQLite; não substitui prova logada em produção).
- Limites: MP4 H.264/AAC indisponível no teste do Codex (VP9/Opus pode
  não abrir em alguns aparelhos), exportação em tempo real com aba ativa,
  legendas manuais sem transcrição, vídeo/perfil não persistem após
  recarregar, sem teste em celular físico/Safari/Firefox/Neon/OAuth real.
  Calendário não aprovado. Sem push/deploy/gasto/publicação.

## Rodada 5 Codex PR #2 (18a80db) integrada localmente

- Head `18a80db` sobre integração rodada 4 `28fa446`, merge de 3 vias sem
  conflito (pacote local idêntico à base nos 13 arquivos existentes;
  resultado idêntico ao head nos 18 arquivos). Novos: `static/projeto.js`,
  `tests/projeto.test.js`, `tests/test_mcp_rascunho.py`, `docs/RODADA-5.md`,
  `tools/auditoria_rodada5.py`; `.gitignore` exclui `/rascunhos-mcp-*/`.
- Vídeo/perfil ganham persistência local: IndexedDB (fechar/abrir aba
  recupera vídeo, título, número, zoom, legenda, estilo, posição, corte e
  perfil), cópia portátil `.andre` exportar/importar/limpar (sem
  criptografia; cópia inválida rejeitada), importação SRT/VTT editável e
  reconhecimento local condicionado a pt-BR instalado (fallback SRT/VTT,
  sem texto inventado; microfone bloqueado por Permissions-Policy).
- Preparação manual por ID na fila: legenda, capa, alt, colaboradores,
  privacidade e horário apenas interno, sem disparo, sem POST de perfil/
  projeto/preparação; preparações separadas com limpeza individual.
- MCP stdio ampliado: análise de referência, listagem/leitura da sessão e
  criação confirmada de rascunhos JSON isolados (até 20 por sessão,
  120/2.000 caracteres; cliente sem elicitação não grava; sem leitura de
  arquivos preexistentes).
- Preservados P0–P8, clique duplicado, Paulista, galeria retomável 94,
  marca d'água @Afernandescorretor em faixa segura fora da imagem/rosto,
  CRECI só por comando explícito, calendário não aprovado sem agendador.
- Testes locais: **78 Python OK** (76 + 2 MCP) e **13 JavaScript OK**
  (`node --test tests/local.test.js tests/projeto.test.js`); `node --check`
  app/local/projeto e `py_compile` OK. Codex reportou 102 Python
  aprovados/103/1 ignorado e 13 JS (78 + 25 módulos só do repositório).
- Screenshots Vídeo e perfil 360/390/430 sem rolagem horizontal em
  `../auditoria-visual-video-perfil-r5/` (fixture com estado real de
  servidor local SQLite; não substitui prova logada em produção).
- Limites: transcrição real positiva não demonstrada no navegador testado,
  IndexedDB depende de espaço/conta/dispositivo/origem, cópia `.andre`
  sem criptografia, horário sem disparos, MCP depende de cliente confiável
  para confirmação humana, sem celular físico/outros navegadores/Neon/
  OAuth real. Sem push/deploy/gasto/publicação.

## Rodada 6 — uso (local, sem deploy)
- Galeria: 94 catalogadas + 1 avatar/extra = 95 vagas; seleção até 95.
- Miniaturas sincronizadas e catálogo paginados em 24, lazy/async e retry até 3 vezes.
- Público da geração independente do público salvo na Marca.
- Geração padrão de 1 rascunho, com opção de 3.
- Testes fictícios do CRM fora da vista principal por padrão.
- Aba Marca edita e salva identidade, público, assinatura, cores/kit e regras.
