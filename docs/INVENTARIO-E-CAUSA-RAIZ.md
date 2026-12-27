# Inventário de Versões e Causa Raiz — Plataforma do André

> **Escopo:** documento de QA/documentação. Não altera código, não publica nada.
> **Regras vigentes:** André é o primeiro usuário; comercialização só depois de validação real.
> Nada aqui promete aprovação de financiamento, viralização ou resultado comercial.
> **Data de referência:** 26/12/2026 (America/Sao_Paulo).

---

## 1. Inventário das versões conhecidas

### 1.1 Space “Plataforma de Conteúdo”

- **Slug:** `plataforma-de-conteudo`
- **O que tinha:**
  - Gerador visual em fluxo, identidade preto/dourado.
  - Semana de conteúdo 28/12/2026 a 03/01/2027 em revisão.
  - Gate de compliance com 9 itens.
  - CTA único de WhatsApp.
  - Aba da família fictícia oficial (Carlos, Sandra, Duda e Bob — personagens fictícios, realistas, não 3D; peças públicas devem identificá-los como fictícios).
  - Ciclo conversa → lead → visita previsto no fluxo.
- **O que passou no reteste do cliente exigente (conexão):** regra de mídia, gate 9/9, ciclo conversa/lead/visita, semana, CTA único, agentes e peça da família.
- **Por que foi reprovado para uso diário:** geração em um toque **sem prova registrada no painel** na sessão/conexão do cliente exigente. Ou seja: na sessão de quem desenvolveu funcionava/aparecia; na sessão de quem testava, a geração falhava ou não deixava rastro verificável.
- **Pendências já conhecidas à época:** nada aprovado nem publicado; publicação manual; logo/foto oficiais do André ainda faltando.
- **Veredito QA:** **não aprovado para uso diário** até existir geração registrada na sessão do próprio usuário testador.

### 1.2 Semana corrigida (arquivos locais)

- **Local:** `~/workspace/side-chats/48136d4c-3379-4e14-b8b9-034aa7c2cade/.home/workspace/semana-corrigida/`
- **Conteúdo verificado em disco (26/12/2026):**
  - Pastas por dia: `01-segunda-reels`, `02-terca-carrossel-fgts`, `03-quarta-stories-visita`, `04-quinta-post-processo`, `05-sexta-carrossel-conta`, `06-sabado-stories-caixinha`, `07-domingo-reels`
  - `README.md`, `GUIA-CORRIGIDO.md`, `TEXTOS-E-LEGENDAS.md`, `CHECKLIST-GRAVACAO.md`, `EVIDENCIA-CORRECOES.md`
  - `fonte-unica.json`, `payloads-plataforma.json`, `registro-palavras-chave.csv`, `manifesto-pecas.txt`
  - `gerar_semana_corrigida.py`, `QA-folha-de-contato.png`, `semana-corrigida-28dez-03jan.zip`
- **Natureza:** correção editorial/operacional da semana 28/12–03/01 fora do Space — fonte única, payloads, checklist de gravação e evidência das correções. Serve como **referência de conteúdo e de QA**, não como plataforma.
- **Limite:** arquivos estáticos não provam geração em um toque dentro do painel, nem registram tentativas por usuário/sessão.

### 1.3 Base Codex `Plataforma__1.zip`

- **Tamanho/estrutura reportados:** 19 entradas, ~922 linhas.
- **O que tinha:** catálogo local, testes 9/9 passando.
- **Nota de avaliação:** 3,5–4/10.
- **Furo crítico de compliance encontrado:** a frase **“Seu financiamento já está certo.”** passava nos gates.
  - Isso é promessa implícita de aprovação de financiamento — proibido pelas regras do projeto (IA propõe, André decide; nenhum agente promete aprovação).
  - Um gate que deixa passar essa frase não é gate: é checklist decorativo. Testes 9/9 com esse furo indicam testes que não cobrem o caso adversário mais importante.
- **Veredito QA:** base descartável como produto; aproveitável, no máximo, como esqueleto/catálogo local depois de reescrever compliance com testes adversariais.

---

## 2. Comparativo entre versões

| Critério | Space `plataforma-de-conteudo` | Semana corrigida (arquivos) | Base Codex `Plataforma__1.zip` |
|---|---|---|---|
| Forma | Space interativo, gerador preto/dourado em fluxo | Arquivos locais (pastas por dia, JSON, CSV, ZIP) | Código empacotado, 19 entradas / ~922 linhas |
| Semana 28/12–03/01 | Em revisão dentro do painel | Corrigida, com guia, textos, checklist e evidência | Não é o foco (catálogo local) |
| Compliance | Gate de 9 itens; 9/9 no reteste | Correções documentadas em `EVIDENCIA-CORRECOES.md` | **Falha:** “Seu financiamento já está certo.” passava |
| CTA | WhatsApp único | Payloads/registro de palavras-chave | Não evidenciado como rastreável |
| Família fictícia | Aba própria (Carlos/Sandra/Duda/Bob) | Referência nas peças da semana | Não evidenciado |
| Geração em um toque | **Sem prova registrada na sessão do cliente exigente** | Não se aplica (estático) / script local de geração da semana | Não evidenciado com prova por sessão |
| Testes | Reteste manual exigente: itens aprovados, P0 aberto | Folha de contato QA + manifesto | 9/9 automatizados, mas sem caso adversário-chave |
| Publicação | Manual; nada publicado | Manual; nada publicado | Nada publicado |
| Pronto p/ uso diário do André? | **Não** (P0 de geração/prova) | Parcial: serve para gravar/postar manualmente a semana | **Não** (nota 3,5–4/10, furo de compliance) |
| Pronto p/ vender? | Não | Não | Não |

**Leitura honesta:** nenhuma das três versões, isolada, é a plataforma final. O Space tinha a melhor experiência e o gate mais sério; a semana corrigida tem o conteúdo mais confiável; a base Codex mostra o risco de confiar em “testes verdes” sem teste adversário de compliance.

---

## 3. Causa raiz das falhas de geração

### 3.1 Sintoma

Geração em um toque falhava / não aparecia na sessão do cliente exigente, sem prova registrada no painel. Para o colaborador/testador, o erro era opaco: não dava para distinguir “não clicou”, “clicou e falhou”, “gerou em outra sessão” ou “serviço externo caiu”.

### 3.2 Causa raiz (não é “bug de botão”)

1. **Geração dependente de sessão/serviço externo** — o resultado dependia de estado que não pertencia de forma verificável à sessão de quem testava.
2. **Sem tentativa registrada antes da chamada** — se a chamada externa falhava no meio, não sobrava registro de que houve tentativa, com qual entrada, em que horário, para qual usuário.
3. **Sem prova persistida no painel** — sucesso sem artefato/registro consultável depois é indistinguível de falha. “Funcionou aqui” não é evidência.
4. **Erro opaco para colaborador** — sem etapa, código de erro e próximo passo, o testador não consegue reportar nem repetir; o desenvolvedor não consegue reproduzir.

Em resumo: **o sistema tratava geração como efeito colateral de uma chamada, não como operação registrada, idempotente e auditável.**

### 3.3 Correção exigida (critério de aceite, não promessa)

- [ ] **Tentativa registrada antes** de qualquer chamada externa: id da tentativa, usuário/sessão, entrada (hash ou payload), horário, etapa inicial `registrada`.
- [ ] **Idempotência:** repetir o toque/clique com a mesma chave não duplica peça nem cobrança; retorna a mesma tentativa ou seu estado.
- [ ] **Histórico por etapa:** `registrada → validando compliance → gerando → pronta | falhou (etapa + motivo legível)`, visível no painel.
- [ ] **Motor local determinístico** como caminho padrão (mesma entrada → mesma saída, funciona sem serviço externo), e **adaptador Ollama opcional identificado** quando usado — a peça registra qual motor gerou.
- [ ] **Prova visível:** artefato + registro da tentativa acessíveis na sessão de quem gerou; link/ID citável no reporte de QA.
- [ ] **Erro acionável:** mensagem diz etapa, causa provável e o que fazer (tentar de novo, ajustar texto, usar motor local), sem stack trace cru para o André.
- [ ] **Teste de aceite na sessão do testador:** o P0 só fecha com geração registrada na sessão do cliente exigente / do André, não na sessão de quem desenvolveu.

### 3.4 O que não resolve

- Trocar o modelo/serviço externo sem registro prévio.
- Adicionar spinner ou toast de sucesso sem persistência.
- Testes automatizados sem caso adversário de compliance (ver furo da base Codex) e sem teste de falha no meio da geração.

---

## 4. Riscos que continuam abertos

- Compliance por lista de frases é frágil: variações (“financiamento garantido”, “aprovado na certa”, “sem análise”) precisam de testes adversariais contínuos e revisão humana do André antes de publicar.
- Logo/foto oficiais ausentes limitam peças finais.
- Publicação continua manual — isso é aceitável nesta fase e até desejável para controle, mas deve ser dito, não escondido.
- Nenhuma versão prova resultado comercial; métrica válida é conversa qualificada / lead / visita (ver `PLANO-VALIDACAO-30-DIAS.md`).

## 5. Conclusão QA

O problema central não foi falta de tela bonita nem de conteúdo: foi **falta de prova**. Plataforma para corretor só merece confiança quando cada geração deixa rastro, cada peça passa por trava de compliance que resiste a frase proibida, e o André consegue repetir o fluxo sozinho, na sessão dele, todo dia.
