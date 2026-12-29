# Plataforma de Conteúdo André Fernandes

Ferramenta pessoal do Andre. Nada publica, nada envia, nada gasta.
Publicação só manual, com aprovação dele.

## Rodar local

```bash
PLATAFORMA_SENHA=troque-esta-senha \
PLATAFORMA_SEGREDO=um-segredo-longo-com-mais-de-32-caracteres \
python3 app.py
# http://127.0.0.1:8050
```

Sem senha em ambiente local, o acesso abre para desenvolvimento.
Em produção (`AMBIENTE=producao` ou `PUBLIC_HOST` definido), o servidor
**não sobe** sem `PLATAFORMA_SENHA` e `PLATAFORMA_SEGREDO` forte.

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

## Testes

```bash
python3 -m unittest discover -s tests -v
```
