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
- `DATABASE_URL`: obrigatória em produção, Internal Database URL do Postgres do Render.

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
- Schema idempotente versão 2: `estado`, `schema_migrations`, `audit_logs`.
- SQLite é somente desenvolvimento/teste local fora de produção.
- Aprovação registra e-mail autorizado, data, versão e hash do conteúdo.
  Exportação só libera peça aprovada com autoria e hash.
- Backup lógico privado, sem imprimir URL/segredo:

```bash
python tools/backup_estado.py exportar backup-privado.json
python tools/backup_estado.py restaurar backup-privado.json --confirmar-restauracao
```

Arquivo de backup fica fora do Git e de chat. Para prova final, usar também
backup gerenciado/pg_dump do Render em ambiente autorizado e restaurar em
banco de teste. Criar peça de teste marcada, redeployar, recuperar a peça,
conferir miniatura autenticada e remover o teste só depois da prova.

## Interface P1

Dez áreas: Hoje, Criar, Calendário, Biblioteca, Imagens, Conversas,
Agência 360, Resultados, Marca e Compliance. Hoje é mesa de vendas sem
métrica inventada. Calendário é seleção estratégica de 90 dias; Biblioteca
é estoque pesquisável com Bíblia 720 paginada. Galeria usa miniatura SVG
gerada por rota autenticada, honesta sobre original privado ainda não
sincronizado; nenhum original entra no repositório público.

## Conteúdo

- `data/agencia360.json`: esteira de 90 dias, Bíblia 2027 presencial e
  faceless, calendário 4 a 10/01/2027 e galeria por referência de nome de
  arquivo. Nenhuma imagem privada de referência de terceiro entra no pacote.
- Regras vigentes e conflitos aparecem na tela inicial da plataforma.
