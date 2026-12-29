# Rodada 7 • Estratégia editorial

Base `1ec391b` pós-PR #3. Branch `engenharia/andre-r7-dalea`. Implementação em `f793be2`. A aba Estratégia usa os componentes, a paleta e o acervo da plataforma do André.

## Como conferir

1. Em **Perfil e estratégia**, confira André Fernandes, Corretor de Imóveis, MCMV e São Paulo inteira (capital). Edite os campos, salve e recarregue. Voltar ao salvo descarta edições do formulário. Restaurar padrões exige salvar para persistir. Os textos de dor e promessa são propostas editoriais editáveis, sem previsão de resultados.
2. Edite nicho, público, dor, promessa e pilares. A estratégia fica no estado autenticado, sem migração de banco. Alterar o público e os pilares atualiza Marca e Oficina. Salvar outro campo preserva o público específico da geração. As restrições editoriais continuam valendo.
3. Em **Semana**, selecione uma semana ISO do acervo. A lista usa datas planejadas, inclusive reprogramações. Mostra as cinco primeiras pautas livres e planejadas. O mapa editorial em estrategia.py liga os 90 IDs AF a referências CA da Bíblia. Os pilares alternam na ordem salva. A geração exclui exemplos numéricos das páginas de apoio e exige revisão de vigência. Se faltar material ou houver bloqueio, o lote não é salvo parcialmente. As peças ficam sem data de publicação. Não há alteração de aprovação do calendário.
4. Confira **Insights da conta**. Alta prioridade identifica bloqueios existentes. Quick win sugere revisar um rascunho sem bloqueios. Oportunidade aponta uma pauta livre. Sem peças, há indicação de ausência. Não são estimativas de desempenho.
5. Em **Fonte**, informe uma referência e um trecho autorizado de 20 a 1.500 caracteres. O roteiro determinístico cita o trecho e delimita o que exige verificação. URL HTTPS sem credenciais, parâmetros ou fragmentos. A consulta opcional no navegador é restrita a www.gov.br e www.caixa.gov.br, sem credenciais ou redirecionamentos, HTML/texto até 1 MB, em até 8 segundos. Depende de CORS. Para as demais URLs ou leitura indisponível, cole o trecho. O teste usa uma resposta interceptada, sem consultar sites reais. PDF.js 4.10.38 distribuído localmente em static/pdfjs com licença Apache 2.0, carregado sob demanda. Uma página de PDF com texto por vez, arquivo até 5 MB, sem OCR ou senha. O arquivo fica no dispositivo. Referência e trecho selecionado vão ao projeto privado ao gerar. Não usar material sensível.
6. Em **Refinar**, selecione uma peça real e edite título ou roteiro. Compare original e proposta. A prévia não persiste alterações. A confirmação verifica a assinatura da peça e da proposta antes de criar outro rascunho, com novo ID e ligação à origem. Não transfere arte, mídia, legenda ou aprovação. Edição concorrente invalida a prévia.
7. Confira os limites no cabeçalho, campos e avisos. Não há publicação, conexão social, agendamento ou aprovação automática. CRECI depende de comando explícito na peça. Renderização e zonas seguras existentes preservadas. Nenhuma mudança nos personagens da família ou no CRM.

## Verificação local

Na raiz, com Python, Pillow, Node, Chromium, Playwright e FFmpeg. Executar os roteiros de navegador separadamente por causa da gravação em tempo real.

```sh
python -m unittest discover -s tests -v
node --test tests/*.test.js
for f in static/*.js; do node --check "$f" || exit 1; done
python tools/auditoria_uso.py
python tools/auditoria_rodada3.py
python tools/auditoria_rodada4.py
python tools/auditoria_rodada5.py
CAPTURA_R7=/tmp/rodada7.pdf python tools/auditoria_rodada7.py
git diff --check 1ec391b HEAD
```

| Conjunto | Casos | Aprovados | Falhas | Ignorados |
|---|---:|---:|---:|---:|
| Python | 118 | 117 | 0 | 1 |
| JavaScript | 14 | 14 | 0 | 0 |
| Total | 132 | 131 | 0 | 1 |

Seis novos casos em tests/test_estrategia.py. O único ignorado foi test_skill_cobre_cenarios, skill fora do pacote. Testes funcionais adicionais usam SQLite temporário e mídia sintética. Sem Neon de produção, OAuth real, aparelho físico, Safari ou Firefox.

[Capturas de componentes em Chromium móvel](../evidencias/rodada7.pdf). Perfil a 360 px, semana a 390 px, fonte, PDF, comparação e insights a 430 px. A barra fixa foi ocultada apenas no recorte das capturas. As validações de largura usaram a interface normal nas três larguras. O exemplo de bloqueio é uma peça sintética da auditoria.

Passaram os cinco roteiros acima. A auditoria de uso decodificou 45 miniaturas sem erros de rede, confirmou 95/95 e recuperou uma falha induzida. A rodada 3 confirmou retomada, proteção contra clique duplicado e recusa do 96º. Na rodada 4, o primeiro teste encontrou um seletor ambíguo após a inclusão do novo campo Pilares. Limitado o seletor ao formulário da Oficina, passou integralmente. WebM VP8 e VP9 com 2,82 s, MP4 VP9 com 2,74 s de áudio Opus, 540×960. A rodada 5 confirmou restauração de mídia, IndexedDB e fila sem duplicação. A rodada 7 verificou as quatro telas em cada largura, restauração, persistência, cinco rascunhos, três categorias de insight, fontes e preservação integral da aprovada.
