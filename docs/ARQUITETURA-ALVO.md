# Evolução proposta

Separar o roteador de app.py dos serviços restantes por contrato testado. Manter uma única implementação de sessão e aprovação. A fachada app.Banco conserva imports e configuração antigos. O próximo candidato a extração é o fluxo legado de exportação. Preparar os pixels antes da escrita e revalidar os dados mutáveis antes do commit.

| Tecnologia avaliada | Decisão nesta entrega |
|---|---|
| FastAPI e Uvicorn | Adiar troca do servidor até provar equivalência de OAuth, CSP, cookies, limites, saúde e inicialização. ASGI sozinho não acelera a rasterização. |
| Pydantic e OpenAPI | Contratos explícitos em APIS.md, validação por tipo e testes diretos. Considerar geração de schema para reduzir divergência entre JS e Python. |
| Psycopg e SQLite | Manter drivers atuais. SQL parametrizado e transações locais permitem testar as duas bases sem novos serviços. |
| SQLAlchemy e Alembic | Adiar ORM e novo executor de migração. A expansão das tabelas exige uma linha única de revisão, sem migrações concorrentes de ferramentas diferentes. |
| Processamento assíncrono | Processo separado com SQLite e FFmpeg para vídeo local. Não há worker em produção. |
| React, TypeScript e Vite | A nova área usa Canvas e JS sem etapa de build. Migrar componente por componente após medir bundle, testes de teclado e paridade de salvamento. |

A prioridade seguinte é retirar conversas do agregado após simular migração, reconciliação e reversão. Paginar histórico de versões e separar fotos dos documentos para não replicar base64 a cada edição. Depois, introduzir validação de renderização independente do cliente e armazenamento externo apenas se houver autorização específica.
