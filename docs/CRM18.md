# R11 e R18 · CRM e inteligência comercial

## Dados e versão

A aplicação continua pessoal, com acesso compartilhado apenas entre contas autorizadas. Não há separação comercial de organizações. O domínio de conversa e indicadores foi extraído para backend/crm.py. A projeção SQL, a ligação de versões e a reserva de intenção estão em backend/crm_repo.py.

O agregado estado mantém a conversa canônica e o backup v2. A migração 4 projeta o CRM em crm_conversations, com ID primário, índice de ordem por escopo e unicidade de ator autenticado, marca de teste e chave. O ator inicial vem do histórico do servidor. A escrita HTTP reserva a intenção por INSERT ON CONFLICT DO NOTHING e sincroniza agregado, projeção e auditoria na mesma transação. Uma falha reverte a reserva. A leitura por intenção usa a projeção, preserva o ID e recupera a versão editada. Uma assinatura de criação divergente devolve 409. Em dados antigos sem assinatura, a compatibilidade é pela chave. Intenções ficam retidas enquanto a conversa existir, inclusive após reinício. A interface preserva a chave pendente no sessionStorage da aba até confirmação ou descarte explícito. O cadastro seguinte recebe outra chave.

Antes da migração, produzir e verificar cópia privada isolada. Uma base no formato anterior é projetada durante inicialização em ambiente descartável. Duplicatas históricas de intenção preservam o documento e apenas a primeira tem a reserva SQL. IDs repetidos distintos exigem análise antes de prosseguir. Reabertura não duplica os registros. Para reversão, usar um banco novo e uma cópia pré-migração verificada. Nunca reabrir a base migrada com escritor legado, que não mantém a projeção atualizada. Backup com projetos deve ser recuperado por código que conheça o formato completo. Não há remoção definitiva nesta rodada.

## Contratos em /api/v1

Estas rotas exigem sessão autorizada. Escritas exigem também JSON, CSRF da sessão e até 16 KiB no CRM. Respostas privadas usam no-store. A interface atualiza os painéis com o registro devolvido e os indicadores após o commit.

| Método e caminho | Entrada | Saída |
|---|---|---|
| GET /crm/conversations | limit 1–100 (20), offset 0–1000000 (0), order asc ou desc, etapa, incluir_teste 0 ou 1 | items, total, limit, offset. Por padrão, ignora testes e ordena do mais recente para o mais antigo |
| POST /crm/conversations | nome, palavra_chave, canal e campos comerciais. chave_idempotencia obrigatória com 1–80 caracteres ASCII alfanuméricos ou ponto, hífen, sublinhado, dois pontos | conversa, resultados, duplicado_evitado |
| POST /crm/conversations/teste | Mesmo corpo, escopo fictício forçado | Mesmo retorno, fora das métricas |
| POST /crm/conversations/atualizar | id e revisao inteira igual ao tamanho do histórico atual, campos editáveis | Conversa com histórico incrementado e resultados |
| GET /analytics | Sem parâmetros | resultados com período, contagens, taxas, atribuição e motivos de perda |

Erros de contrato 400, sessão 401, CSRF 403, registro ausente 404, conflito de versão ou chave 409, excesso de tamanho 413 e indisponibilidade 503. Clientes anteriores continuam usando /api/conversas. O envio legado sem chave não garante repetição segura.

## Atribuição e funil

A nova interface registra origem, título e versão, campanha, palavra, canal, interesse, observações mínimas, histórico, próxima ação e retorno. A peça precisa existir, ser compatível com o escopo e coincidir com a versão atual na criação. Uma edição posterior da peça não muda a origem registrada. O cadastro separa atribuição declarada, provável, comprovada e desconhecida. A comprovação no fluxo v1 exige referência manual sem dados pessoais. Não há validação documental externa nem prova de causalidade. Sem publicação de origem, o atendimento fica sem crédito atribuído. As métricas preservam atribuições históricas legadas, que podem não ter versão ou referência.

O painel contabiliza etapas, qualificação, visitas, propostas, perdas, vendas e indicações. Exibe período dos cadastros, denominadores e mínimo de dez atendimentos para taxas. Atribuição por peça considera versão e somente origens comprovadas. Dois atendimentos com intenções diferentes podem ter o mesmo nome e palavra. A regra antiga de duplicidade por nome e palavra se mantém para itens sem chave. A projeção evita varrer o JSON no GET paginado, mas o painel legado ainda carrega a lista, e a escrita mantém leitura e sincronização do conjunto. Não é uma prova de capacidade de produção.

## Ensaios reproduzíveis

Na raiz em ambiente local isolado, executar com Python, Pillow, Playwright, Chromium, psycopg e binários PostgreSQL locais no PATH para a última prova.

```sh
PYTHONPATH=tests python -m unittest -v test_correcoes_fechamento test_crm10 test_crm18 test_p3_p4_p5 test_pacote
python tools/auditoria_crm18.py
PYTHONPATH=. python tools/auditoria_crm_pg.py
```

- 54 casos dirigidos passaram, incluindo os quatro de tests/test_crm18.py. Uma primeira seleção fora da ordem de descoberta carregou app antes da configuração sintética dos testes legados e produziu erros de autenticação. Durante integração, cinco casos dependentes de /api/state também falharam por erro de tipo na estratégia. Repetição após correção e na ordem indicada passou.
- [Rede em Chromium](../evidencias/r18/rede.json) a 390 px. Após perder a resposta do POST, recarregar, reenviar e criar nova intenção, os totais foram 1, 1 e 2. Cada operação, inclusive edição, disparou apenas uma requisição à API do CRM. Nenhuma transferiu estado completo ou Bíblia.
- [PostgreSQL temporário](../evidencias/r18/postgres.txt). Quatro conexões em socket Unix privado disputaram a mesma intenção sem o lock global de HTTP. Uma reserva confirmada e três recusadas pela restrição SQL. A verificação usa a fixture de PostgreSQL da R10 e isola a conexão de cada thread. Sem banco de produção, envio de mensagens, API paga ou publicação.
