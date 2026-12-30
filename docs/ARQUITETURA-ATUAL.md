# Arquitetura após as rodadas 11 a 20

A base é a R10 no commit a68af02 do PR #8. O anexo mestre tem o mesmo blob 54e78acf2ae891e6e100efc466af3f68afab151e. A branch de integração é engenharia/andre-r11-arquitetura. A implementação mantém o servidor e a autenticação existentes.

```mermaid
flowchart TD
  UI[HTML, CSS, JS] --> HTTP[app.py · sessão, host e CSRF]
  UI --> Canvas[editor.js · camadas e revisão]
  UI --> Local[local.js e projeto.js · IndexedDB e mídia]
  Canvas --> HTTP
  HTTP --> P[backend/projects.py]
  HTTP --> CRM[backend/crm.py e crm_repo.py]
  HTTP --> E[estrategia.py e editorial_local.py]
  E --> B[Bíblia estática]
  HTTP --> AF[AF Editorial · Pillow]
  HTTP --> DB[backend/database.py]
  P --> DB
  CRM --> DB
  DB --> SQL[(SQLite ou PostgreSQL)]
  CLI[tools/fila_video.py · processo local] --> F[SQLite privado e FFmpeg]
```

A API compartilha identidade e decisão de titular. O dashboard carrega dados operacionais e omite o texto da Bíblia. A biblioteca pede a coleção quando aberta. O cache de leitura do arquivo editorial tem uma entrada, invalidada por caminho, inode, tamanho ou modificação. Dados privados continuam com no-store. O painel ainda inclui o agregado de peças, conversas e a esteira.

A renderização de prévia AF usa uma fotografia autorizada, calcula pixels sem reservar uma transação de escrita e verifica a miniatura novamente. O salvamento confere direitos, hash da foto, token da prévia, origem e compliance dentro da transação. Uma revogação concorrente impede a gravação. A exportação legada de peças ainda envolve trabalho de CPU na transação. A camada de projetos grava versões independentes sem o lock compartilhado do agregado. A aplicação permanece pessoal.

O pagamento, publicação e processamento remoto não fazem parte desses fluxos. O worker de vídeo usa arquivos privados locais e não lê o banco HTTP.
