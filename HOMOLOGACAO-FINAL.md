# Homologação final — execução dos agentes (2026-12-26)

## Entregue e provado
- Cliente Groq real em `groq_client.py`: lê `GROQ_API_KEY` só do ambiente, endpoint OpenAI-compatible da Groq, modelo padrão `openai/gpt-oss-120b` (override `GROQ_MODEL`), JSON estruturado, sem registrar segredo.
- Geração peça por peça com contexto compacto (André/CRECI/SP/MCMV/público/região/tema/objetivo/palavra fixa), validação de esquema e tamanhos, compliance 9/9 depois da IA.
- Fallback local rotulado por peça se Groq falhar; histórico/registro com modelo, tokens_in, tokens_out, custo_usd=0 no gratuito/limites e semana corrigida (offset 0 = semana 1).
- CTA natural curto na semana: COMECO, FGTS, VISITA, PROCESSO, CONTA, FAMILIA, CONVERSA; semanas seguintes usam palavras naturais diferentes, sem COMECO2/FGTS3 nas primeiras 4 semanas.
- Roteiro Reels visível na UI (`details open`) e com tempos 0-3s/3-18s/18-35s/35-45s + teleprompter.
- Compliance expandido contra promessa indireta (ex.: "vai sair sim", "qualquer renda", "sem comprovação"), mantendo bloqueio de "Seu financiamento já está certo."
- Template visual melhorado: fundo cheio gradiente+silhueta urbana, título enorme em caixa alta com ajuste anti-clipping, última linha dourada, uma ideia por peça, rodapé CRECI com fonte ajustável anti-clipping. Amostra: `evidencias/arte-nova-1080x1350.png`.
- Testes: 16/16 OK (`testes-final.txt`), incluindo mock Groq com 7 chamadas, modelo/tokens/custo, fallback e promessa indireta. Sem chave real e sem gasto nos testes.

## Como ligar em produção
1. No Render, manter `GROQ_API_KEY` como variável secreta (valor nunca em código/chat/Drive).
2. Deploy deste pacote. Gerar semana e conferir Histórico: modelo `groq:openai/gpt-oss-120b`, tokens >0, custo 0.
3. Se aparecer fallback, o histórico nomeia a falha; corrigir causa sem defender entrega.

## Limites honestos restantes
- Não testado com chave real aqui (por regra: sem segredo/gasto); prova real é o primeiro histórico no Render após deploy.
- Foto cheia ainda é fundo gráfico, não foto real/família embutida; logo/foto oficiais de André e arquivo da logo MCMV continuam pendentes dele.
- Vídeo/Whisper, publicação automática/agendamento nas redes, banco estável multiusuário/LGPD e validação 30 dias não estão finalizados neste pacote.
- Nada foi aprovado, agendado ou publicado. Sem dado real.
- Nota honesta: 6,5/10 fundação executável com IA pronta para ligar; sobe só com prova Groq no Render, arte com foto real e uso diário medido.

## Travas anti-alucinação executadas (2026-12-26, noite)
- `fonte_unica.py`: fonte única versionada (`fonte-unica-2026.12.26.2`, hash registrado) de perfil, família, marca e regras; logo/foto oficiais e logo MCMV como pendentes, nunca inventados.
- `travas.py`: validação independente do gerador (não importa compliance/editorial), gates T1–T5 somados aos 9 gates em `compliance.aprovavel` — aprovação e geração bloqueiam se qualquer trava falhar.
  - T1 fonte única versionada registrada na peça; peça de fonte antiga bloqueia.
  - T2 identidade da família: Carlos/Sandra/Duda/Bob exigem rótulo "personagens fictícios" em legenda e visual; contradições com as fichas (Carlos de óculos, Sandra cabelo solto/curto, Duda cacheada/adulta, Bob coleira não-azul/grande) bloqueiam; tema FAMILIA exige os quatro.
  - T3 número forte (R$, %, 2+ dígitos, mil/reais/por cento) só com fonte oficial com URL+data ou exemplo ilustrativo com premissas e "não é promessa"; CRECI, tempos de roteiro e datas não contam.
  - T4 inventado bloqueia: preço R$ fora de exemplo, metragem, nome de empreendimento, bairro não autorizado no perfil/fonte, taxa/subsídio numéricos, logo oficial, depoimento/citação atribuída, aprovação garantida.
  - T5 checklist visual registrado na peça (`checklist_visual`): fundo cheio do template, título legível/uma ideia, CTA no visual, CRECI, fictício identificado, sem placeholder no texto, formato válido; marca oficial pendente registrada à parte.
- Histórico: registro da geração e `registro_geracao` por peça com modelo, tokens_in/out, custo_usd, versão da fonte única e versão das travas; passo de geração no histórico nomeia fonte e travas.
- Prompt Groq reforçado: proibido inventar bairro/imóvel/taxa/subsídio/logo/depoimento; saída continua validada pelas travas depois da IA, com fallback local rotulado.
- Testes: 25/25 OK (`testes-travas.txt`), 9 novos em `tests/test_travas.py`. Sem chave real, sem gasto, nada aprovado/publicado.
- Limites: travas de texto não conferem rosto em imagem gerada (identidade visual segue nas fichas + aprovação do André); lista de bairros é conhecida, não exaustiva; número por extenso simples (dois/três) não bloqueia sozinho; prova Groq real continua sendo o histórico no Render após deploy.
