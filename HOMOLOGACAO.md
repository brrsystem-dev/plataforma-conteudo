# Relatório de homologação — Plataforma de Conteúdo

Versão: plataforma-final (base Codex Plataforma__1.zip evoluída) · 26/12/2026
Nada publicado, nenhum gasto, nenhum dado real. André = primeiro usuário.

## Nota honesta: 6,5 / 10

Real e provado: Missões 01, 02 e 03 executadas com evidência (abaixo),
vídeo MP4 de exemplo, família oficial aplicada, funil completo, autenticação
local e aprovação exclusiva por versão.
Simulado/limitado: motor padrão é local determinístico (não é IA generativa
em nuvem; adaptador Ollama local existe, sem inferência real comprovada);
vídeo tem áudio silencioso aguardando gravação do André; publicação manual.
Falta para 10: logo/foto oficiais, IA real comprovada em uso, gravação real
de vídeo, validação de 30 dias de uso diário, segurança/LGPD/multi-tenant de
produção, agendamento/analytics conectados e diferenciação comercial provada.

## Prova item a item

| Item | Problema | Alteração | Cenário / esperado | Observado | Evidência | Decisão |
|---|---|---|---|---|---|---|
| Inventário e versões | Três versões paralelas sem fonte única | Inventário comparado + causa raiz | Saber o que é base e o que foi reprovado | Tabela completa | docs/INVENTARIO-E-CAUSA-RAIZ.md | Aceito |
| Causa raiz da geração | Geração sem tentativa registrada nem prova no painel | Tentativa gravada antes de gerar, histórico por etapa, idempotência, recuperação | Falha vira registro recuperável, não erro opaco | Etapas tentativa→estratégia→geração→compliance→persistido em todo job | evidencias/homologacao-execucao.txt | Aceito |
| Geração real registrada | Botão sem demonstração | Motor local determinístico identificado + adaptador Ollama opcional com modelo registrado | Geração conclui e aparece no histórico com modelo/agentes | 3 semanas concluídas, modelo registrado | evidencias/homologacao-execucao.txt | Aceito com limite (sem IA em nuvem) |
| Estratégia personalizada | Pautas genéricas | Objetivo e justificativa por peça a partir de bairro/público | 7 pautas com objetivos diferentes | 7 objetivos distintos por semana | engine/editorial + teste | Aceito |
| Conteúdo completo | Peça vazia fora da plataforma | Objetivo, justificativa, roteiro por cenas, legenda, texto visual, CTA vinculados | Nenhum campo vazio | Teste valida todos os campos | evidencias/testes-saida.txt | Aceito |
| Compliance indireto | "Seu financiamento já está certo." passava | 9 gates com promessa direta e indireta | Frase bloqueada | Gate de resultado = False | evidencias/homologacao-execucao.txt + teste | Aceito |
| Persistência | Histórico sumia / não provado | SQLite, lote atômico, reabertura | Reiniciar e recuperar integral | Teste de persistência + banco de homologação | evidencias/homologacao.sqlite3 | Aceito |
| Três gerações semanais | Duplicação e sem prova | Palavra-chave exclusiva no banco | 21 propostas sem duplicação | 21 peças, 21 palavras-chave únicas | evidencias/homologacao-execucao.txt | Aceito |
| Meu dia / calendário | Fila parcial | Abas Meu dia e Calendário com funil e marca | Semana inteira visível | Interface + smoke | evidencias/smoke-servidor.txt | Aceito |
| Edição/regeneração/versão | Sem versionamento | Edição individual, regeneração parcial, nova versão invalida aprovação | Alterar depois de aprovar bloqueia exportação | Teste de versão | evidencias/testes-saida.txt | Aceito |
| Autenticação/aprovação exclusiva | Sem login, aprovação difusa | Senha local, sessão HttpOnly, aprovação só do André por versão | Sem login = 401; agente não aprova | Smoke 401→login→gerar→aprovar; teste PermissionError | evidencias/smoke-servidor.txt | Aceito (piloto local) |
| Kit de marca persistente | Logo/foto sumiam ao recarregar | Marca no banco; exportação travada sem logo/foto | Sem marca, exportação bloqueada com aviso | Smoke: export sem marca = 400 | evidencias/smoke-servidor.txt | Aceito; logo/foto reais pendentes |
| Excelência visual | Arte fora do produto / genérica | 2 carrosséis completos, 2 capas de Reels, 2 sequências de Stories, autoridade, família | Preto e dourado, rodapé CRECI, CTA único, dimensões certas | 20 artes verificadas por PIL + folha de contato | evidencias/MANIFESTO-VISUAL.md, QA-folha-de-contato.png | Aceito |
| Vídeo MP4 | Só capa/roteiro | MP4 1080×1920 com cenas, legendas SRT, teleprompter, checklist | Arquivo reproduzível | 12s h264/aac via ffprobe | evidencias/video/ | Aceito como exemplo; voz real pendente |
| Família oficial | Identidade inconsistente | Foto aprovada aplicada com aviso de fictício; trava documentada | Mesmo rosto, aviso na arte | familia.png | evidencias/familia.png, acervo/FAMILIA-OFICIAL.md | Aceito |
| WhatsApp/qualificação/visita | Resultado só em esquema | Funil Conversa→Qualificada→Lead→Agendada→Realizada por palavra-chave | Ciclo completo sem enviar mensagem | Teste de funil completo | evidencias/testes-saida.txt | Aceito (registro manual) |
| Segurança/LGPD/arquitetura | Sem auth, sem caminho comercial | Auth local, loopback, CSP, SQL parametrizado; caminho documentado | Piloto seguro; produção explicitamente não pronta | Docs + smoke | docs/ARQUITETURA-E-SEGURANCA.md | Aceito como piloto |
| Validação 30 dias | Promessa sem uso real | Plano com métricas conversa/lead/visita | Não fingir que aconteceu | Plano declarado não realizado | docs/PLANO-VALIDACAO-30-DIAS.md | Pendente por natureza |

## Testes

13 testes automatizados passando (`evidencias/testes-saida.txt`), incluindo
promessa indireta, três semanas/21 propostas, idempotência, persistência,
aprovação exclusiva, bloqueio após alteração, exportação travada sem marca,
funil completo, marca persistente e dimensões de arte.
Smoke de servidor autenticado em `evidencias/smoke-servidor.txt`.

## Pendências para subir a nota

1. Logo e foto oficiais do André (destrava exportação final).
2. Geração registrada na sessão do André e reteste do cliente exigente.
3. IA real comprovada (Ollama local com inferência registrada ou provedor
   autorizado sem despesa surpresa).
4. Gravação real de Reels com voz do André.
5. 30 dias de uso diário medindo conversa qualificada, lead e visita.
6. Produção: TLS, multi-tenant isolado, LGPD, backup/restauração, monitoramento.
