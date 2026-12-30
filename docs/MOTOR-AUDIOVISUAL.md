# Editor local de vídeo • Rodada 16 e integração de imagem R17

Na aba Vídeo e perfil, importe um vídeo autorizado e com duração definida. A timeline mostra a posição, os intervalos aceitos em vermelho e as falas em dourado. Marque início e fim ou preencha os segundos, corte e restaure. Os intervalos sobrepostos são unidos para a conta de duração e para os tempos de legendas. A detecção de pausas preserva os cortes manuais. Os tempos de edição sempre se referem ao original. A montagem pode sair em 0,75×, 1×, 1,25× ou 1,5×.

O zoom e o deslocamento horizontal e vertical permitem ajustar o quadro. A foto opcional de abertura substitui até dois segundos de imagem e desvanece no final. A imagem é recodificada localmente, sem metadados da foto de origem, para o projeto. Título, legendas e assinatura ocupam faixas independentes da área da foto ou vídeo. A escolha de recorte ainda exige revisão humana para proteger rostos.

A análise de silêncios também mede o pico de amostras em todos os canais. O botão de ajuste calcula o ganho até −1 dB com limite de 200%. Há controle manual e entrada e saída graduais. A medição de pico não equivale à loudness integrada. O editor usa o áudio do vídeo original e não chama serviços de voz, áudio ou música.

Importe SRT/VTT ou edite as falas manualmente. A transcrição em pt-BR depende de reconhecimento local disponível no navegador. Os tempos dos arquivos exportados consideram intervalo removido e velocidade. A versão IndexedDB e a cópia privada .andre guardam fonte, ajustes, abertura, cortes e falas. A cópia não tem criptografia. Guarde em local privado.

A prévia trabalha a 540 × 960. Para Full HD, selecione 1080 × 1920. O editor desenha novamente sobre o segundo canvas, com área de imagem 1080 × 1240 e restante reservado aos textos. Opções de 24 ou 30 FPS e 3, 6 ou 8 Mb/s são alvos. MediaRecorder opera em tempo real. Carga de CPU, latência para buscar o próximo quadro e codecs influenciam o resultado. Mantenha a aba visível. Cancelamento interrompe a gravação. Antes do download, o navegador verifica assinatura, resolução decodificada e duração quando indexada. Confira áudio e sincronismo antes de usar. Nada é publicado.

## Reprodução no ambiente local

Na raiz com Python, Pillow, Playwright, Chromium, Node, FFmpeg e FFprobe, em ambiente isolado sem credenciais externas.

```sh
node --test tests/local.test.js tests/projeto.test.js tests/video16.test.js
python tools/auditoria_video16.py
python tools/auditoria_rodada4.py
python tools/auditoria_rodada5.py
```

Os testes usam uma mídia de teste sintética. Não há prova de transcrição positiva em voz real, reconhecimento de rosto, precisão quadro a quadro, editor multifaixa com reordenação de cenas ou edição avançada por palavras. A fila de publicação permanece manual e independente.

## Evidências locais em evidencias/r16

- Node com 18 aprovações, entre elas 4 novos casos de cortes, tempos, ganho, cópia privada e recusa de mídia externa. Chromium 156, SQLite temporário e rede externa bloqueada. R4 decodificou WebM VP8/Opus, WebM VP9/Opus e MP4 VP9/Opus em 540 × 960. R5 verificou fallback de transcrição, reabertura, restauração e recusa de mídia corrompida. Ver node.txt e regressao.txt.
- O ensaio R16 usou padrão de teste e ruído rosa sintético, abertura, fala SRT, corte de 2,3 a 2,8 s, fade de 0,25 s, recarga, cancelamento e reexportação. A página coube em 360, 390, 430, 768, 1366 e 1920 px. A primeira tentativa Full HD VP8 expirou e outra tentativa com 30 FPS e 6 Mb/s reteve só seis pacotes de vídeo sob carga. A auditoria rejeitou esse resultado.
- Com `python tools/auditoria_video16.py --fps 24` e VP9/Opus a 3 Mb/s, o WebM de 1080 × 1920 foi decodificado em Chromium e FFmpeg. FFprobe leu 30 pacotes de vídeo até 3,337 s e 58 de áudio até 3,442 s. DTS em ordem nos dois fluxos. Evidências em editor.pdf, medicao.json e montagem.webm. O resultado equivale a cerca de nove quadros por segundo, aquém do alvo. A fonte tem 480 × 640, portanto a resolução do canvas não comprova detalhe Full HD da imagem original.
- O ensaio adicional VP9/Opus com alvo de 30 FPS e 3 Mb/s excedeu 35 s de espera pelo download. Full HD a 30 FPS continua pendente. O teste mantém esse alvo como padrão. A captura em tempo real precisa ser complementada futuramente por codificação com relógio de quadros independente do desempenho da tela. Transcrição pt-BR ficou indisponível no Chromium de teste. O aviso antigo de DTS não se repetiu no WebM VP9 medido a 24 FPS, sem garantia nos demais ambientes.

## Processamento local separado

Com FFmpeg e FFprobe instalados, use uma pasta privada fora do repositório e confirme direitos somente para material autorizado com áudio.

```sh
python tools/fila_video.py /tmp/privado adicionar --video /tmp/original.webm --trechos '[[2,4],[0,1.5]]' --direitos-confirmados
python tools/fila_video.py /tmp/privado listar
python tools/fila_video.py /tmp/privado processar
```

Para cancelar, use o subcomando cancelar --id seguido pelo identificador listado. O SQLite local guarda caminho e hash. O processamento é manual, com dois threads, limite de 180 segundos, duas tentativas e retomada após expiração de 210 segundos. Reserve 120 px no rodapé. O fluxo monta trechos sem as sobreposições e legendas do navegador.

Execute python tools/provar_fila16.py para repetir o ensaio sintético de quatro segundos com cortes reordenados, duplicação, cancelamento e recuperação. Em [fila.json](../evidencias/r16/fila.json), o MP4 H.264 tem 105 quadros em 3,5 s a 1080 × 1920, AAC de 3,493 s e DTS em ordem. A verificação com FFmpeg passou. O resultado de 30 FPS se aplica a esta fila.
