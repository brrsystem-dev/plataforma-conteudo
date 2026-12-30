> **R11–R20** · O PR #9 integra projetos, campanhas, editor, CRM e vídeo local. [Relatório atual](ENTREGA-R11-R20.md). O registro abaixo é histórico.

# Estado atual · R10

Desenvolvimento na branch engenharia/andre-r10-estabilidade. Base 8ceb75b do PR #6. O commit 8edffd2 recupera o mestre e o 6b363b2 implementa as correções. Veja PROGRESSO.md para comparação de Git e reproduções. Sem mudanças de produção ou schema.

## Verificação local

Linux em CPU, Python 3.12.14, psycopg 3.3.11, Pillow 13.0.0, Node 24.22.3, Chromium 156 e dados sintéticos.

| Suíte | Antes | Depois |
|---|---|---|
| Python | 128 passaram, 1 ignorado | 142 passaram, 1 ignorado |
| Node | 14 passaram | 14 passaram |
| Navegação Chromium | 84 em seis larguras | 84 em seis larguras |

Nenhuma falha final. test_skill_cobre_cenarios exige skill ausente do pacote. Sem build ou verificador de tipos configurado. Provas em [evidencias/r10](../evidencias/r10), incluindo [resultados visuais](../evidencias/r10/ui/README.md), [36 capturas](../evidencias/r10/ui/comparacao.pdf), logs Python e Node, PostgreSQL e confirmação de exportação AF. Não houve nota humana editorial ou estética.

Na raiz, em ambiente de teste sem credenciais e com venv ativo, executar os comandos abaixo. Para a auditoria opcional de Postgres, use initdb e pg_ctl no PATH como usuário comum. Neste ensaio a distribuição pgserver 0.1.4 forneceu os binários Linux PostgreSQL 16.2 em diretório temporário fora da aplicação.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node --test tests/*.test.js
for f in static/*.js; do node --check "$f" || exit 1; done
PYTHONPATH=. python tools/auditoria_pg10.py
python tools/auditoria_r10.py depois
```

O ensaio PostgreSQL em socket Unix privado validou concorrência em quatro conexões, rollback, restauração v2, detecção de parada e reinício com dados. No SQLite o CRM foi testado em dois processos. As provas de lentidão HTTP e falha de DNS usam simulação. O roteiro de perda de resposta no navegador está em CRM10.md. O vídeo e os projetos locais foram verificados separadamente da cópia do servidor.
