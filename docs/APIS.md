# Contratos HTTP

Login Google e sessão da plataforma. Enviar cookie de sessão nas rotas privadas. POST e PATCH exigem Content-Type application/json, X-CSRF da sessão e um objeto JSON com menos de 12.000.000 bytes. A resposta normal passa por App.reply com X-Request-ID e Cache-Control no-store. Erros incluem error, às vezes bloqueios. Respostas típicas 400 para entrada inválida, 401 sem sessão, 403 sem permissão ou CSRF, 404 ausente, 409 conflito de versão ou intenção, 422 validação editorial e 503 banco indisponível. O dashboard pode sinalizar infraestrutura pendente no próprio conteúdo. Não há publish ou aprovação em lote.

| Método e caminho | Entrada e resposta |
|---|---|
| GET /api/state | Contrato completo legado com base editorial. |
| GET /api/v1/dashboard | Inicialização, csrf, perfil, estado, indicadores, semanas, laboratório e calendário. base.biblia inicia vazia. |
| GET /api/v1/knowledge | items com acervo editorial sob demanda. |
| GET /api/v1/projects | limit de 1 a 100, padrão 25, offset não negativo, project_type opcional. items com metadados e total, por atualização decrescente e ID. |
| POST /api/v1/projects | title até 200 caracteres, project_type design, video, storyboard ou campaign e document objeto até 10 MB serializados. Retorna project em draft v1. |
| GET /api/v1/projects/{id} | project do dono com document, title, version, project_type, status e parent_id. |
| PATCH ou POST /api/v1/projects/{id} | version atual e title ou document. Salva nova versão em draft. |
| GET /api/v1/projects/{id}/versions | items com version, created_at e title em ordem decrescente. |
| POST /api/v1/projects/{id}/restore | version e source_version. Acrescenta uma versão em draft. |
| POST /api/v1/projects/{id}/duplicate | version e title opcional. Novo projeto v1 com parent_id. |
| POST /api/v1/projects/{id}/archive | version. Arquiva sem excluir o histórico. |
| POST /api/v1/projects/{id}/approve ou /export | version. Exige titular, dono, design e verificação de conteúdo. Exportação devolve a versão aprovada para renderizar no navegador. |
| GET e POST /api/v1/crm/conversations | Ver CRM18.md para idempotência, paginação, teste, atualização e GET /api/v1/analytics. |
| POST /api/estrategia/comparar | tema, publico e formato do laboratório. Retorna dois roteiros em ordem aleatória, sem gravar. |
| POST /api/estrategia/campanha | Mesmos campos e estilo opcional pergunta ou exemplo. Grava um rascunho sujeito a compliance. |
| POST /api/estrategia/preferencia | id e versao da peça de laboratório e usar booleano. Somente titular. Escolha revogável, sem aprovar. |

Exemplo de corpo para criar um projeto de planejamento

```json
{"title":"Visita ao bairro","project_type":"storyboard","document":{"pages":[]}}
```

Somente o tipo design dispõe de aprovação gráfica. O editor e tests/test_projects11.py demonstram o documento gráfico mínimo com assinatura reservada. Os endpoints de saúde permanecem documentados em SAUDE10.md.
