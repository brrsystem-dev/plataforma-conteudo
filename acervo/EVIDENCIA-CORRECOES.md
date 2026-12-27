# Evidência de correções — semana 28/12/2026 a 03/01/2027

Status: pacote corrigido para revisão do André e reteste do cliente exigente. Nada foi publicado.

## Correções por P0

1. **Identidade visual**
   - Sistema visual refeito com a cor cadastrada `#FFC531`, fundo claro, preto de contraste, handle `@afernandescorretor`, cidade São Paulo/SP e assinatura consistente.
   - Foto e logo não foram localizadas nos arquivos fornecidos; nenhuma logo foi inventada. Quando houver asset confirmado, ele deve entrar no template e as peças devem ser regeneradas.

2. **Identificação profissional**
   - Todas as 34 peças trazem rodapé legível: “André Fernandes | Corretor de Imóveis | CRECI 265764-F”.
   - Legendas comerciais repetem a identificação completa.

3. **CTA único e rastreável**
   - Removida a mistura WhatsApp na arte / direct na legenda.
   - Cada conteúdo tem um único CTA de WhatsApp com palavra-chave: COMEÇO, FGTS, VISITA, CONVERSA, CONTA, MEDO e BOLSO.
   - Arte final, legenda, roteiro e primeiro comentário aplicável usam a mesma instrução.
   - `GUIA-CORRIGIDO.md` e `TEXTOS-E-LEGENDAS.md` trazem link `wa.me` com a palavra-chave pré-preenchida.
   - `registro-palavras-chave.csv` registra data, palavra-chave, conteúdo de origem, consentimento, próximo passo, conversa qualificada, lead, visita e opt-out.

4. **Reels e stories como produção assistida**
   - Cada Reels tem capa, 5 quadros de texto na tela com tempo, fala e cena, legenda, primeiro comentário e checklist.
   - Stories de visita e caixinha marcam explicitamente o que depende de foto/vídeo real ou da caixinha nativa.
   - Nenhuma capa é apresentada como vídeo pronto.

5. **Arte e texto da mesma fonte**
   - `fonte-unica.json` é a fonte estruturada dos textos das artes, legendas, primeiros comentários, CTAs, roteiros e pendências.
   - `gerar_semana_corrigida.py` gera PNGs, guia, textos, checklist e registro a partir dessa fonte.
   - Carrossel FGTS mostra nas artes o exemplo em faixas: imóvel R$ 250–300 mil, entrada R$ 50–60 mil, FGTS R$ 15–25 mil e restante ilustrativo de R$ 25–45 mil, com premissas e ressalva.
   - Post de processo usa exatamente as 3 perguntas do texto na arte e na legenda.

6. **QA visual**
   - Geradas 34 peças PNG: Reels/stories em 1080×1920 e carrosséis/post em 1080×1350.
   - Folha de contato inspecionada visualmente com todas as peças.
   - Inspeção em tamanho real de capa de Reels, card numérico FGTS, story de visita, post de processo, card numérico de custo total e story da caixinha.
   - Corrigidos glifo de seta quebrado, excesso de espaço vazio, contraste e tamanho de texto.
   - Na inspeção final não foram observados textos cortados ou ilegíveis; rodapés e CTAs permanecem dentro das margens.

## Validação executada

- Contagem e dimensões dos PNGs conferidas por script.
- CTAs e palavras-chave conferidos entre fonte única, guia e textos.
- Busca textual sem CTA de direct e sem promessa de aprovação/subsídio/entrada zero como oferta.
- Números permanecem ilustrativos, em faixas, com premissas e ressalvas.

## Limitações e P0 ainda dependentes do André

- Foto/logo oficiais ausentes dos arquivos fornecidos.
- Vídeos dos Reels e da caixinha ainda precisam ser gravados.
- Fotos/vídeos reais da visita ainda precisam ser capturados; os espaços estão marcados como pendentes.
- Caixinha nativa do Instagram precisa ser inserida na publicação.
- André precisa aprovar tom, artes, legendas e exemplos antes de publicar.
- Regras vigentes devem ser reconferidas antes da publicação, especialmente na virada do ano.
