# Plano de Validação de 30 Dias — Uso Diário pelo André

> **Escopo:** plano de QA/documentação. Não altera código, não publica nada.
> **Regras vigentes:** André é o primeiro usuário; comercialização só depois.
> Nada aqui promete aprovação de financiamento, viralização ou resultado comercial.
> **Honestidade:** este plano **ainda não aconteceu**. Nenhum número abaixo é resultado; são definições, metas de processo e critérios de decisão.
> **Data de referência:** 26/12/2026 (America/Sao_Paulo).

---

## 1. Pergunta que os 30 dias devem responder

> O André consegue, sozinho e todo dia, gerar → revisar (compliance) → publicar manualmente → atender no WhatsApp → registrar conversa/lead/visita, **sem ajuda de desenvolvedor e sem peça sem prova registrada**?

Se a resposta for “sim, com atritos listados”, a plataforma merece evoluir. Se for “só funciona com ajuda” ou “gera sem rastro”, volta para correção — não para venda.

## 2. Definições (para não maquiar métrica)

| Termo | Definição operacional |
|---|---|
| **Peça gerada** | Artefato com tentativa registrada antes, gate aprovado, motor identificado e prova visível no painel |
| **Peça publicada** | Peça gerada que o André publicou manualmente e registrou (data, canal, link/ID quando houver) |
| **Conversa** | Pessoa que chamou no WhatsApp a partir do CTA/palavra-chave da peça e trocou ao menos uma mensagem real (não é clique, não é visualização) |
| **Conversa qualificada** | Conversa em que a pessoa informa, por vontade própria, interesse e dados mínimos de triagem (ex.: cidade/bairro, faixa de renda ou uso de FGTS, prazo) — sem promessa de aprovação |
| **Lead** | Conversa qualificada com contato válido e próximo passo combinado (ex.: simulação orientativa, envio de opções, agendamento) |
| **Visita** | Visita agendada e realizada (registrar agendada × realizada separadamente; falta não conta como realizada) |
| **Falha de geração** | Tentativa registrada que terminou em erro, com etapa e motivo legíveis no painel |

Regras de contagem:
- Visualização, curtida e seguidor **não** são métrica de sucesso aqui; podem ser anotados como contexto.
- Conversa sem origem identificável entra como “origem desconhecida”, nunca atribuída à peça por chute.
- Nenhum dado pessoal além do necessário; registro de lead segue minimização (ver `ARQUITETURA-E-SEGURANCA.md`).

## 3. Rotina diária proposta (processo, não promessa de resultado)

1. **Gerar** a peça do dia em um toque; conferir prova registrada (tentativa, motor, gate).
2. **Revisar** texto/imagem: compliance 9 itens, família fictícia identificada quando aparecer, CTA único WhatsApp, sem promessa de financiamento.
3. **Publicar manualmente** e registrar canal/horário/link.
4. **Responder** conversas no WhatsApp com triagem honesta (orientar, não garantir aprovação).
5. **Registrar** no fim do dia: peças geradas/publicadas, conversas, qualificadas, leads, visitas agendadas/realizadas, falhas e atritos.
6. **Anotar atrito** em uma linha: o que travou, quanto tempo custou, o que o André fez para contornar.

Tempo-alvo de processo (meta interna, a medir — não garantia): geração + revisão em poucos minutos por peça; registro do dia em menos de 10 minutos. Se passar disso todo dia, é defeito de produto, não “falta de disciplina”.

## 4. Cronograma em blocos

### Dias 1–7 — Sobrevivência do fluxo
- Foco: gerar todo dia na sessão do André, com prova; publicar manualmente; registrar sem exceção.
- Semana de referência inicial: conteúdo 28/12/2026–03/01/2027 já corrigido serve de base, se o André aprovar cada peça.
- Critério de passagem: 7 dias de registro completo (mesmo com zero conversa) e nenhuma geração sem prova.

### Dias 8–14 — Repetibilidade
- Foco: variar formato (reels, carrossel, stories, post) mantendo CTA único e palavra-chave por peça.
- Medir: qual formato gera conversa (não curtida), tempo por peça, falhas por etapa.
- Critério: André opera sem ajuda; atritos repetidos viram lista priorizada de correção.

### Dias 15–21 — Qualificação
- Foco: melhorar triagem no WhatsApp (perguntas mínimas, respostas-modelo honestas, próximo passo claro).
- Medir: taxa conversa → qualificada → lead; motivos de desqualificação (sem expor dado pessoal no relatório).
- Critério: definições de qualificada/lead aplicadas igual todo dia; nenhuma promessa de financiamento nas conversas revisadas.

### Dias 22–30 — Visita e decisão
- Foco: converter lead em visita agendada/realizada quando houver fit real; registrar faltas e motivos.
- Medir: lead → visita agendada → realizada; tempo de resposta no WhatsApp.
- Critério: relatório final com números reais (inclusive zeros) e decisão registrada: continuar, corrigir e repetir, ou pausar.

## 5. Planilha/registro mínimo diário

| Data | Peça (ID da tentativa) | Publicada? Canal/hora | Conversas | Qualificadas | Leads | Visitas agend. | Visitas realiz. | Falhas de geração | Atrito do dia |
|---|---|---|---|---|---|---|---|---|---|
| AAAA-MM-DD |  |  |  |  |  |  |  |  |  |

Resumo semanal: somas, taxas conversa→qualificada, qualificada→lead, lead→visita realizada, falhas por etapa, tempo médio por peça, top 3 atritos.

## 6. Critérios de decisão ao fim dos 30 dias

**Seguir para piloto/comercialização desenhada** somente se, com dados reais:
- Uso diário sustentado pelo André sem dependência de desenvolvedor.
- Zero peça publicada sem prova registrada e sem gate aprovado.
- Registro completo o bastante para confiar nas taxas (buraco de registro = número inválido).
- Conversas/leads/visitas existirem em nível que o André julgue valer o esforço — **sem meta inventada aqui**: o limiar comercial é decisão do André com os números na mão, não promessa deste plano.

**Corrigir e repetir** se: geração falha sem erro legível, registro vira burocracia, compliance deixa passar promessa, ou o tempo por peça inviabiliza a rotina.

**Pausar** se: o André não usar no dia a dia mesmo com fluxo funcionando — produto que o primeiro usuário não usa não deve ser vendido para o segundo.

## 7. O que este plano não faz

- Não garante conversa, lead, visita, venda ou financiamento aprovado.
- Não substitui revisão humana nem publicação manual nesta fase.
- Não transforma 30 dias de uso em prova estatística ampla; é validação de uso real por um usuário, o primeiro.
- Não autoriza compartilhar dados de leads fora do necessário para atendimento.
