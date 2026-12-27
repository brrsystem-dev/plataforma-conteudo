# Comparativo com Referências — Plataforma do André

> **Escopo:** documento de QA/documentação. Não altera código, não publica nada.
> **Regras vigentes:** André é o primeiro usuário; comercialização só depois.
> Nada aqui promete aprovação de financiamento, viralização ou resultado comercial.
> **Honestidade:** comparativo qualitativo a partir do posicionamento conhecido das referências e do estado real da nossa plataforma em 26/12/2026. Preços, planos e funcionalidades mudam; antes de qualquer decisão comercial, conferir nas fontes oficiais de cada produto.
> **Referências:** BestContent, Dalea AI, 8digit Planner, Predis, Planable, Metricool, mLabs, Vista Social.

---

## 1. Mapa rápido das referências

| Referência | Natureza (resumo) | Força típica | Limite para o caso do André |
|---|---|---|---|
| **BestContent** | Conteúdo/IA para redes, referência inicial do projeto | Volume e variedade de conteúdo pronto | Genérico: não nasce MCMV, sem trava de compliance do nicho |
| **Dalea AI** | IA de conteúdo/marketing, referência inicial do projeto | Geração assistida por IA | Genérico; promessa de financiamento continuaria sendo risco do usuário |
| **8digit Planner** | Planejamento de conteúdo, referência inicial do projeto | Organização/calendário | Planejar não é qualificar conversa no WhatsApp |
| **Predis** | Geração de posts/vídeos com IA para redes | Criativo rápido em escala | Otimiza post, não conversa qualificada/lead/visita MCMV |
| **Planable** | Planejamento, revisão e aprovação em equipe | Fluxo editorial e aprovação | Forte para equipe/agência; pesado para corretor solo e sem vertical imobiliária |
| **Metricool** | Agendamento + analytics de redes | Métricas e calendário multicanal | Mede rede social; não mede, por si, lead/visita do corretor |
| **mLabs** | Gestão/agendamento de redes (Brasil) | Operação social em português, relatórios | Genérico para social media; sem compliance MCMV nem família fictícia do André |
| **Vista Social** | Gestão social multicanal/agência | Escala, clientes, relatórios | Ferramenta de agência; excesso para primeiro usuário solo |

Leitura: as referências vencem em **maturidade de produto** (contas, agendamento, analytics, suporte). Nenhuma, pelo posicionamento conhecido, nasce com a trava e a métrica específicas do corretor MCMV que o André precisa.

## 2. Onde somos melhores (ou podemos ser, se o P0 fechar)

1. **Vertical MCMV de verdade:** pauta, linguagem, objeções e triagem pensadas para primeiro imóvel / Minha Casa, Minha Vida — não template genérico trocando a foto.
2. **Compliance como trava:** gate de 9 itens que **bloqueia** promessa de financiamento (o furo “Seu financiamento já está certo.” da base Codex é o exemplo do que a trava precisa impedir, com teste adversário). Nas referências genéricas, esse risco fica com o usuário.
3. **CTA WhatsApp único e rastreável:** uma ação, palavra-chave/origem por peça, caminho curto até a conversa — em vez de otimizar curtida.
4. **Família fictícia oficial:** Carlos, Sandra, Duda e Bob, personagens fictícios identificados, dão continuidade narrativa sem copiar família real nem fingir cliente de verdade.
5. **Métrica por conversa/lead/visita:** sucesso é conversa qualificada → lead → visita realizada, não alcance. Isso muda pauta, CTA e triagem.
6. **Prova de geração:** tentativa registrada antes, idempotência, motor local determinístico (+ Ollama opcional identificado) e histórico por etapa — desenhado a partir da falha real apontada pelo cliente exigente.
7. **Primeiro usuário real:** produto moldado no uso diário do André antes de vender; referências genéricas moldam para o mercado médio.

> Ressalva QA: itens 2 e 6 só são vantagem quando provados na sessão do André/cliente exigente. No papel, toda ferramenta é boa.

## 3. Onde somos piores (sem maquiagem)

| Dimensão | Referências | Nós hoje |
|---|---|---|
| Contas/auth/TLS/multi-tenant | Produtos maduros, vários usuários/clientes | Uso local, um usuário; SaaS não pronto (ver `ARQUITETURA-E-SEGURANCA.md`) |
| Agendamento/publicação automática | Central em Metricool, mLabs, Vista Social, Planable | **Manual**, por decisão desta fase |
| Analytics das redes | Dashboards, histórico, comparativos | Registro manual focado em conversa/lead/visita |
| Biblioteca de templates/mídia | Ampla, testada em escala | Limitada; logo/foto oficiais do André ainda faltando |
| Colaboração/aprovação em equipe | Planable/Vista Social fortes nisso | Fluxo pensado para o André solo + revisão dele |
| Suporte, cobrança, SLA | Estrutura comercial existente | Não existe; comercialização é depois |
| Robustez operacional | Backup, monitoramento, escala | Não comprovados para produção |
| Variedade criativa de IA | Predis/Dalea/BestContent geram em volume | Motor local determinístico troca variedade por prova e previsibilidade |

## 4. O que falta para superar (na ordem certa)

### Para superar no nicho (antes de pensar em escala)
- [ ] Fechar P0: geração em um toque com prova registrada na sessão do usuário, erro legível, idempotência.
- [ ] Gate adversário contínuo: lista viva de frases proibidas/variações + revisão humana; zero promessa de financiamento publicada.
- [ ] Validar 30 dias de uso diário com métricas conversa qualificada/lead/visita (ver `PLANO-VALIDACAO-30-DIAS.md`).
- [ ] Logo/foto oficiais e kit visual fechado preto/dourado aplicado sem retrabalho.
- [ ] Biblioteca MCMV própria: pautas por objeção (FGTS, entrada, renda, prazo, bairro), formatos testados com o André, família fictícia consistente.

### Para empatar no básico de produto
- [ ] Auth, TLS, isolamento entre corretores, LGPD, backup com restauração testada, monitoramento (detalhe em `ARQUITETURA-E-SEGURANCA.md`).
- [ ] Agendamento/publicação assistida **sem** remover revisão humana e trava de compliance.
- [ ] Relatórios simples que juntem peça → conversa → lead → visita, sem dashboard de vaidade.
- [ ] Onboarding de corretor MCMV em minutos, suporte com limite declarado, termos e cobrança claros.

### Para superar de verdade
- [ ] Provar, com dados de vários corretores (não só do André), que a vertical gera mais conversa qualificada por peça que ferramenta genérica — sem prometer isso antes de medir.
- [ ] Compliance auditável por peça (versão do gate, motor, aprovador) como argumento comercial para corretor e imobiliária.
- [ ] Triagem WhatsApp integrada ao registro de lead/visita, com minimização de dados e LGPD levada a sério.

## 5. Posicionamento honesto sugerido

Não somos “mais um gerador de post”. Somos, em construção: **plataforma vertical para corretor MCMV que trava promessa proibida, leva para uma conversa rastreável no WhatsApp e mede lead/visita — validada primeiro no uso diário do André.**

Enquanto P0, validação de 30 dias e base SaaS não fecharem, qualquer frase mais forte que isso seria marketing à frente do produto — exatamente o erro que o cliente exigente foi chamado para impedir.
