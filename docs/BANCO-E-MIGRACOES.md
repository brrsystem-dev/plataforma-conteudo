# Persistência e reversão

A inicialização local cria tabelas ausentes e registra migrações de forma idempotente. A revisão 4 acrescenta a projeção CRM e o conjunto de tabelas de projetos. As tabelas de projetos são verificadas em cada inicialização. SQLite ativa chaves estrangeiras. O PostgreSQL usa psycopg e espera limitada por instrução da migração. Nenhum comando foi executado em produção.

```mermaid
erDiagram
  projects ||--|{ project_versions : possui
  project_versions ||--o| approval_records : recebe
  estado ||--o{ crm_conversations : projeta
```

Projetos têm ID aleatório, owner_id, status, tipo, datas, versão e referência à cópia de origem. A chave composta de versão protege o histórico. A atualização condicional exige a versão e o status lidos no servidor. Em quatro atualizações da mesma versão, uma avançou e três receberam conflito. Um projeto novo nunca recebe a aprovação da origem.

No CRM, a intenção é única por ator e escopo de teste. A fonte canônica ainda é o documento de estado. A migração conserva duplicatas históricas com apenas uma reserva. O repositório verifica uma cópia serializada do CRM durante a transação e dispensa a sincronização da projeção se ela permaneceu idêntica. A mudança real do CRM ainda percorre a coleção. Consulte CRM18.md.

Backup v2 inclui studio_v1 dentro do estado protegido pelo checksum quando há projetos. O servidor extrai esse campo ao restaurar e grava tabelas, miniaturas e estado atomicamente. A restauração de projetos exige destino vazio. Arquivos são privados e podem conter fotos, dados do titular e versões. Mídia em IndexedDB e fila FFmpeg precisam de cópia local separada.

Para ensaio de reversão, guardar um snapshot verificado na revisão anterior, migrar uma cópia isolada, testar, comparar contagens e hashes e retornar à cópia anterior em ambiente separado. Não apontar código da R10 para uma base migrada. A R10 não entende as tabelas novas. Antes de qualquer reversão futura, preservar as novas versões em backup e reconciliar dados posteriores. Não há downgrade destrutivo automatizado.

Reprodução local com PYTHONPATH=.:tools:tests python tools/escala11.py e PYTHONPATH=. python tools/auditoria_crm_pg.py, com initdb e pg_ctl locais no PATH, usuário sem privilégios, diretório temporário privado e sem listener TCP. Testes de interrupção e legado em test_crm18, test_projects11 e test_integridade10.
