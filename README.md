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
