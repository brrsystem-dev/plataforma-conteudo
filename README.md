# Plataforma de Conteúdo · André Fernandes

Plataforma vertical para corretor de primeiro imóvel / Minha Casa, Minha Vida.
André é o primeiro usuário; comercialização só depois da validação de uso diário.
**Nada publica sozinho, nada envia mensagem, nenhum gasto, nenhum dado real.**

Identidade preto e dourado · André Fernandes | Corretor de Imóveis | CRECI 265764-F.
Logo/foto oficiais ainda pendentes: gate explícito trava a exportação final.

## Rodar

Requer Python 3.11+ com SQLite e Pillow (`pip install pillow` se faltar).

```sh
cd plataforma-final
python3 -m unittest discover -s tests -v
PLATAFORMA_SENHA='escolha-uma-senha-local' python3 app.py
# abra http://127.0.0.1:8050 e entre com a senha
```

Variáveis: `PORT` (8050), `DB` (data/plataforma.sqlite3),
`PLATAFORMA_SEGREDO` (assinatura da sessão), `GROQ_API_KEY` (opcional, só em variável secreta: modelo gratuito `openai/gpt-oss-120b`, gera peça por peça, com tokens registrados no histórico; sem ela, motor local determinístico, sem rede e sem despesa — o modelo usado fica registrado), `OLLAMA_MODEL` (opcional local).

## O que funciona

- **Geração em um toque** com tentativa registrada antes de gerar, histórico
  por etapa (estratégia → geração → compliance → persistido), modelo e agentes
  identificados, idempotência por chave e recuperação de falha.
- **Estratégia semanal personalizada** (bairro/público do kit de marca) e
  **peça completa**: objetivo, justificativa, gancho, roteiro por cenas,
  legenda, texto visual e CTA único de WhatsApp com palavra-chave exclusiva.
- **Compliance MCMV/CRECI**: 9 gates nomeados travando aprovação/exportação,
  incluindo promessa indireta ("Seu financiamento já está certo." é bloqueado),
  número só com fonte oficial vigente ou exemplo ilustrativo com premissas,
  personagens fictícios identificados e identificação profissional completa.
- **Meu dia, calendário, edição individual, regeneração parcial,
  versionamento** com bloqueio após alteração (aprovação é por versão) e
  **aprovação exclusiva do André**.
- **Estúdio preto e dourado**: PNG 1080×1350 e 1080×1920 por peça, com rodapé
  profissional e selo de logo/foto pendentes enquanto faltarem.
- **Kit de marca persistente** (logo, foto, telefone, bairro, público).
- **Família fictícia oficial** Carlos, Sandra, Duda e Bob, com aviso de
  personagens fictícios nas peças públicas.
- **Atendimento**: funil Conversa → Qualificada → Lead → Agendada → Realizada,
  origem pela palavra-chave, sem enviar mensagem. Métrica é conversa
  qualificada, lead e visita — não curtida.
- **10 agentes com gates** expostos na interface; IA propõe, André decide.

## Estrutura

`app.py` servidor local autenticado (loopback) · `engine.py` SQLite/histórico/
versões/funil · `editorial.py` estratégia e geração · `compliance.py` 9 gates ·
`studio.py` artes PNG · `static/` interface · `tests/` testes ·
`evidencias/` artes, vídeo e saídas de teste · `acervo/` semana e família
anteriores preservados · `docs/` inventário, causa raiz, arquitetura, plano
de 30 dias e comparativo · `HOMOLOGACAO.md` prova item a item.

## Limites honestos

Motor padrão é local e determinístico; com `GROQ_API_KEY` o Groq gera peça por peça e o histórico registra modelo e tokens. Prova real é o histórico no Render após deploy, com tokens maiores que zero. Publicação é manual por pacote exportado.
Sem logo/foto oficiais, exportação final travada. Segurança é de piloto
local autenticado, não de produção multiusuário — ver docs/ARQUITETURA-E-SEGURANCA.md.
Validação de 30 dias é plano, ainda não aconteceu.

## Correção 27/12/2026

Palavra-chave sem número no texto visível: a trava T3 bloqueia número sem fonte, e o sufixo numérico de semana e de peça avulsa fazia a geração falhar de forma intermitente. Agora o sufixo usa só letras. Testes 25/25 em 10 execuções seguidas.
