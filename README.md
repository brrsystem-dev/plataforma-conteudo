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
- `DATABASE_URL`: opcional para subir, recomendada para persistência real.

No Google Cloud, criar projeto, tela de consentimento OAuth e credencial de
aplicativo da Web com o redirect acima. Client ID e secret vão direto no
ambiente seguro do Render.

Sem qualquer variável obrigatória, produção não sobe e o erro lista só os
nomes faltantes. `PLATAFORMA_SENHA` não é usada e pode ser removida do Render.

## Rodar local para teste

Use credenciais OAuth de teste e redirect local cadastrado no Google, ou rode
os testes com mocks:

```bash
python3 -m unittest discover -s tests -v
```

## Persistência

- Com `DATABASE_URL` (Postgres): estado em tabela `estado` chave/valor JSON.
- Sem `DATABASE_URL`: SQLite local (`PLATAFORMA_DB` ou `plataforma.db`).
  No Render Free o disco é efêmero: sem Postgres, peças e conversas podem
  zerar a cada deploy ou reinício.

## Conteúdo

- `data/agencia360.json`: esteira de 90 dias, Bíblia 2027 presencial e
  faceless, calendário 4 a 10/01/2027 e galeria por referência de nome de
  arquivo. Nenhuma imagem privada de referência de terceiro entra no pacote.
- Regras vigentes e conflitos aparecem na tela inicial da plataforma.
