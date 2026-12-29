# Rodada 4 • Vídeo, perfil e memória

Base `6a1a32e` da main. Branch `engenharia/andre-r4-local`. Alterações aditivas, sem migração, sem nova dependência de produção. O editor e o perfil usam somente o navegador. A memória usa a persistência autenticada já existente. A prévia simples da Oficina continua disponível.

## Vídeo e perfil

1. Abra **Vídeo e perfil** e escolha um vídeo autorizado com duração definida. O original não é alterado. O projeto do vídeo e os resultados do perfil ficam na memória da aba. Recarregar ou trocar o arquivo descarta a edição correspondente.
2. Use **Detectar silêncios**. Cada janela de 20 ms precisa ter RMS inferior a 0,01 em todos os canais. Pausas de 0,6 s ou mais recebem sugestão, mantendo 0,1 s em cada extremidade. Somente **Aceitar** pula um intervalo. **Recusar** mantém o som. **Restaurar** devolve a sugestão e mantém o trecho. Ruído e fala baixa afetam o detector. A análise exige áudio decodificável, até 5 minutos e 100 MB. Não há reconhecimento de fala.
3. Pare o vídeo no ponto desejado, adicione uma legenda e ajuste o texto (até 66 caracteres), início e fim em segundos do original. Não sobreponha intervalos. Confira as faixas no alto e na base. O zoom central de 1 a 2 vezes recorta apenas a imagem. O vídeo ocupa no máximo a região vertical de 150 a 770 px, separada do título, número, legendas e assinatura a 923 px. Não há detector de rosto nem inserção de CRECI. Verifique manualmente o conteúdo já presente no original.
4. **Exportar vídeo** gera uma cópia local vertical de 540 × 960 em tempo real. A aba precisa ficar ativa. A montagem usa Canvas, Web Audio e MediaRecorder. Não faz upload nem publicação. A lista depende do suporte declarado pelo navegador. Se a captura falhar ou a assinatura do contêiner não corresponder, não há download simulado. Os cortes dependem do relógio de reprodução e podem variar alguns quadros. Confira a cópia em outro reprodutor antes de usar. MP4 com VP9/Opus tem compatibilidade menor que H.264/AAC.

[Prévia de teste em 390 px com vídeo sintético e legenda na faixa superior](https://github.com/brrsystem-dev/plataforma-conteudo/blob/28fa44634cb4746aa11b1372af9647c696aba06d/evidencias/video-r4-mobile.png)

## Arquivos de perfil autorizados

CSV UTF-8 separado por vírgula ou ponto e vírgula, com cabeçalho. JSON em lista de objetos com as mesmas chaves. Use uma publicação por linha, até 5.000 registros e 3 MB. Informe ao menos um entre `pilar`, `tema` e `gancho`. São aceitos inteiros não negativos para alcance, visualizações, curtidas, comentários, salvos, compartilhamentos, contatos e visitas. Sem separadores de milhar. As demais colunas são ignoradas.

A análise agrupa pelos rótulos informados. Para cada grupo exibe frequência, média por publicação e número de linhas com a métrica selecionada. Zero explícito conta. Ausências ficam de fora. Sem duas médias comparáveis ou em empate não há líder único. São mostrados até 20 grupos por dimensão. A interpretação propõe retestar o melhor resultado observado, sem prever alcance ou atribuir causalidade. A comparação não controla período, tamanho do público ou investimento. Não inclua dados pessoais.

## Memória de marca

Na Oficina, abra **Pilares, limites e exemplos**. Salve só as diretrizes ou gere o plano normalmente. O POST /api/oficina/marca exige sessão e CSRF e atualiza `estado.oficina`. O planejamento distribui os pilares em ordem pelos três roteiros. Exemplos positivos indicam estilo de pergunta, frase curta ou explicação. O gerador não reproduz as alegações dos exemplos.

Use uma expressão ou ação por linha, de preferência como aparece no texto. Expressões vetadas e exemplos negativos são comparados por palavras, sem distinguir acentos e caixa, com tratamento de alguns imperativos e possessivos. Não é um classificador semântico. Sinônimos e instruções abstratas precisam de revisão humana. A geração recusa correspondências e o servidor reaplica as regras vigentes na aprovação e exportação de peças da Oficina e texto exato. Os bloqueios anteriores de compliance continuam ativos. As regras não transcrevem nem revisam automaticamente vídeos. O MCP local usa somente as diretrizes fornecidas à chamada.

## Evidências

- Base com 98 testes Python, 97 aprovados e 1 ignorado. Versão da rodada com 101 testes Python, 100 aprovados, nenhuma falha e 1 ignorado (`test_skill_cobre_cenarios`, skill fora do pacote). Mais 8 testes JavaScript aprovados.
- Em Chromium headless com emulação móvel de 360, 390 e 430 px, conferidos limites dos controles, importação CSV e JSON, alteração de legenda, zoom, título, número e decisões de corte. Sem POST de vídeo ou perfil. Diretrizes salvas separadamente e recuperadas após recarregar.
- Clipe sintético local de quatro segundos, com pausa entre 1,0 e 2,4 s. Uma sugestão aceita. FFprobe identificou vídeo 540 × 960 e áudio Opus nos três arquivos. FFmpeg decodificou áudio não mudo e quadro a 0,5 s com legenda, título e assinatura nas faixas. WebM VP8 e VP9 com 2,82 s de áudio cada, MP4 VP9 com 2,74 s nesta execução. H.264/AAC indisponível no Chromium testado. Sem prova em aparelhos físicos, Safari, Firefox ou produção.
- Scripts de auditoria usam SQLite temporário, Playwright, Chromium e Pillow. A rodada 4 usa FFmpeg e FFprobe apenas para preparar e validar a amostra de teste fora do aplicativo. Para reproduzir a captura, defina CAPTURA_R4 com o caminho de saída PNG.

```sh
python -m unittest discover -s tests -v
node --check static/app.js
node --check static/local.js
node --test tests/local.test.js
python tools/auditoria_rodada3.py
python tools/auditoria_rodada4.py
git diff --check
```
