# AF Editorial 3.0 • Rodada 8

A main consultada estava em `1ec391b`. O PR #4 continuava aberto em rascunho e sem merge, com head `1619dc3`. Para incluir a Estratégia sem alterar o PR #4, a branch `engenharia/andre-r8-visual` parte de `1619dc3` e o PR desta rodada tem como base `engenharia/andre-r7-dalea`. Conferir a base antes de qualquer integração futura.

## Conferência visual

- [Matriz com as doze capas](../evidencias/matriz-af8.pdf)
- [Capas individuais 1080 × 1350](../evidencias/capas-af8.pdf)
- [Medições, configurações e caixas de cada render](../evidencias/qa-af8.json)
- [Editor e resultado em três larguras](../evidencias/mobile-af8.pdf)

Os quatro estímulos são miniaturas sintéticas criadas para a calibração. As pessoas não representam André, familiares, compradores ou depoimentos. Nenhuma foto privada ou original da galeria está incluída. As 12 artes foram renderizadas com o mesmo motor da aplicação. O PDF usa compressão para revisão. A comparação de identidade usa o PNG antes dessa compressão.

## Como usar

1. Sincronizar uma foto autorizada em Imagens e abrir AF Editorial. É possível aproveitar o título de uma peça existente ou editar uma capa por cópia. O editor não altera o calendário nem a peça de origem.
2. Delimitar com o dedo ou mouse um retângulo em torno do assunto, incluindo todos os rostos, cabelos e folga. Também há entrada percentual de esquerda, topo, largura e altura. Por padrão a foto inteira é protegida. Portal e Vértice usam máscaras que podem exigir uma seleção menor. Sem reconhecimento automático de rostos.
3. Escolher a família exata. Ajustar o zoom entre 100% e 200%. O motor procura preencher o quadro, respeita o retângulo e centraliza o assunto quando possível. Recusa corte que invade a proteção. Uma proporção incompatível pode deixar margens na foto.
4. Preencher título e subtítulo, com quebras opcionais. Limites de entrada de 120 e 160 caracteres. O ajuste mede os glifos em pixels, quebra por palavra e reduz o tamanho até o piso de 60 px para título e 36 px para subtítulo. Se não couber, recusa sem truncar. Fontes Liberation Sans e Serif incluídas localmente sob SIL OFL. A arte é voltada a português e não garante cobertura de emojis.
5. Informar a cor hexadecimal ou usar o seletor. A chamada aceita texto livre de até 60 caracteres, dependendo do espaço. Em branco a chamada é omitida. Escolher Pílula, Bloco, Contorno ou Linha. A cor de destaque é mantida, inclusive quando se aproxima do fundo. A tinta do texto é preta ou branca conforme o contraste. O destaque decorativo pode ser discreto se coincidir com o fundo.
6. Gerar prévia e conferir a nota. Para salvar, é preciso ter pelo menos 90, foto autorizada e aprovação nas travas de compliance. O salvamento cria rascunho. A autorização para exportar é individual. O PNG e o pacote passam pela mesma rota de exportação. O pacote inclui a configuração exata e um SVG com PNG incorporado.
7. Para alterar uma versão salva, usar Editar cópia. São preservados o ID da origem, as opções, a referência à miniatura e as impressões digitais da foto e dos pixels. Se a foto for trocada ou a renderização mudar, a saída é bloqueada até nova revisão. Não há substituição por outro modelo. O acervo anterior continua com o renderizador anterior. Sem migração de banco.

## Famílias e direções

A explora manchetes diretas. B explora retratos e enquadramentos com título serifado. C explora recortes horizontais com faixas. Os nomes e dimensões estão em `af_editorial.FAMILIAS`.

| Família | Construção |
|---|---|
| Horizonte | Foto superior e bloco escuro de leitura à esquerda |
| Alvorada | Título serifado central e foto inferior |
| Coluna | Texto em coluna estreita e retrato vertical à direita |
| Margem | Foto vertical à esquerda e coluna direita com assinatura superior |
| Janela | Moldura com respiro e assinatura central acima da foto |
| Panorama | Faixa fotográfica entre título no alto e chamada embaixo |
| Portal | Recorte em arco e leitura em eixo central |
| Vértice | Corte diagonal e título à direita |
| Caderno | Cabeçalho tipográfico com lombada de cor junto à foto |
| Rodapé | Manchete superior, imagem central e faixa inferior destacada |

## Rubrica reproduzível

Nota técnica de composição. Não mede persuasão, beleza, resultados comerciais ou reconhecimento facial. Os critérios usam o raster final e as caixas de glifos, sem bônus por nome de família. Cada parcela é arredondada a uma casa. Todas as razões são limitadas a 1.

| Critério | Peso | Medição |
|---|---:|---|
| Protagonismo da foto e resolução | 20 | 15 × fração de pixels fotográficos visíveis / 0,60, mais 5 × menor razão entre dimensão da miniatura e dimensão visível no respectivo eixo |
| Hierarquia tipográfica | 15 | 15 × tamanho do título / duas vezes o tamanho do subtítulo |
| Respiro | 10 | 10 × distância mínima dos glifos à borda / 60 px |
| Contraste | 15 | 15 × menor contraste de texto / 7. Razão de luminância WCAG com sRGB linearizado. Escolha da tinta de maior contraste, mínimo exigido nos testes de 4,5:1 |
| Marca segura | 15 | Caixa inteira fora do quadro da foto, do título, subtítulo e botão. A posição é calculada a partir da faixa da família e dos obstáculos, preferindo o centro livre quando o botão é omitido |
| Destaque e CTA | 10 | Cor conferida no raster do ornamento e do botão quando presente, presença de linhas equivalente à opção de CTA |
| Escala mobile | 10 | 10 × menor tamanho tipográfico / 39 px, equivalente a 13 px para capa exibida a 360 px |
| Colisões | 5 | Sem interseção entre linhas, mídia e áreas de texto ou entre botão e outros textos |

Colisão, margem inferior a 36 px, área protegida recortada, cor divergente ou amplitude de cinza menor que 64 numa linha impedem gerar. Por isso alguns critérios são binários. O espaço de assinatura é separado fisicamente da foto. O contraste não depende de uma média de luminosidade da foto. Os fundos opacos dispensam um scrim sobre o rosto.

**Diversidade** compara os 66 pares da matriz. Um par é distinto se pelo menos dois de cinco sinais mudarem. O primeiro é interseção sobre união dos retângulos fotográficos inferior a 0,75. Os outros quatro medem deslocamento euclidiano de pelo menos 120 px entre centros médios das linhas do título, subtítulo, assinatura ou CTA. Calcula-se a porcentagem de pares distintos. As medições não usam cor ou nomes. A matriz mantém textos iguais por tema. Um controle com a mesma capa doze vezes resulta em zero. A diversidade geométrica não equivale a preferência de usuários.

| Tema | Direção | Família | Foto | Contraste mínimo | QA |
|---|---|---|---:|---:|---:|
| Primeiro imóvel | A | Horizonte | 56,7% | 11,05:1 | 95,6 |
| Primeiro imóvel | B | Portal | 46,2% | 6,50:1 | 92,2 |
| Primeiro imóvel | C | Panorama | 55,4% | 17,58:1 | 95,3 |
| Mobilidade | A | Coluna | 53,1% | 15,77:1 | 92,2 |
| Mobilidade | B | Janela | 46,9% | 8,97:1 | 93,4 |
| Mobilidade | C | Vértice | 54,7% | 14,56:1 | 95,1 |
| Planta | A | Caderno | 61,5% | 17,62:1 | 96,6 |
| Planta | B | Margem | 52,6% | 19,31:1 | 92,1 |
| Planta | C | Rodapé | 57,0% | 12,55:1 | 94,7 |
| Orçamento | A | Alvorada | 59,6% | 7,75:1 | 96,3 |
| Orçamento | B | Janela | 46,9% | 17,99:1 | 93,4 |
| Orçamento | C | Horizonte | 56,7% | 14,77:1 | 95,6 |

**Média 94,4/100 • Menor nota 92,1 • Diversidade 97,0/100 (64 de 66 pares distintos).** Mínimos da matriz de 90 por capa e 85 para diversidade. O menor contraste de texto foi 6,50:1. A interface mostra a nota da prévia, de cada capa salva e a média daquele acervo.

## Execução e limites

Na raiz, com Python, Pillow (13.0.0 no teste), Node, Playwright, Chromium e FFmpeg. Rodar as auditorias de navegador separadamente, principalmente a de vídeo.

```sh
python tools/calibrar_af8.py /tmp/af8-prova
python -m unittest discover -s tests -v
node --test tests/*.test.js
for f in static/*.js; do node --check "$f" || exit 1; done
CAPTURA_AF=/tmp/mobile-af8.pdf python tools/auditoria_rodada8.py
python tools/auditoria_uso.py
python tools/auditoria_rodada3.py
python tools/auditoria_rodada4.py
python tools/auditoria_rodada5.py
python tools/auditoria_rodada7.py
git diff --check 1619dc3 HEAD
```

| Suíte | Casos | Passaram | Falharam | Ignorados |
|---|---:|---:|---:|---:|
| Python | 125 | 124 | 0 | 1 |
| JavaScript | 14 | 14 | 0 | 0 |
| Total | 139 | 138 | 0 | 1 |

Sete casos Python novos. O skip anterior é test_skill_cobre_cenarios, dependente de skill fora do pacote. Os testes HTTP exercitam a persistência, recarga e exportação das dez famílias e conferem o PNG do SVG exportado contra o da prévia. Também verificam rejeição de composição abaixo de 90, troca de foto, formato inexistente, edição sem prévia válida, CTA omitido ou livre, cor, zoom inseguro, colisões e compliance.

Testes funcionais adicionais no Chromium móvel emulado e banco SQLite descartável. As capturas mostram formulário e cartão em 360 px (Horizonte), 390 px (Coluna) e 430 px (Alvorada). A barra fixa foi omitida apenas durante o recorte das capturas. Salvamento, edição por cópia, recarga e aprovação de teste seguidos por download com igualdade byte a byte do PNG e prévia em todas as larguras. A primeira automação recarregava a aba durante a transferência de imagens. A repetição esperou a decodificação antes de recarregar e passou sem interrupções.

Limites reais: seleção do assunto manual, miniatura de até 480 px ampliada, leitura visual humana ainda necessária. A assinatura é segura por geometria, mesmo se o retângulo manual não cobrir um rosto. Um recorte manual impreciso pode excluir parte da pessoa. A nota não atesta reconhecimento de rosto ou qualidade da foto original. Alterar as fontes ou o ambiente de rasterização pode exigir gerar nova cópia devido à conferência de pixels. Nenhum teste em produção, Neon, login real, dispositivo físico, Safari ou Firefox.

As cinco auditorias anteriores também passaram. Galeria de 45 miniaturas sem falha de rede, contador 95/95, recusa do 96º, CRM isolado, Marca e geração 1/3, fila e IndexedDB, Estratégia e cinco rascunhos. Vídeo 540 × 960 com áudio Opus decodificado em WebM VP8 e VP9 (2,82 s) e MP4 VP9 (2,74 s). Não há mudanças de calendário, de personagens fictícios, de ativação do CRECI ou de publicação.
