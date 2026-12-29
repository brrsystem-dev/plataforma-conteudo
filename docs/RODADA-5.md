# Rodada 5 • Guia de operação e verificação

Incremento sobre 28fa446, PR #2. O editor continua inteiramente local. O projeto e o perfil agora sobrevivem à recarga, substituindo a limitação descrita na rodada 4.

## Legendas

Em **Vídeo e perfil**, selecione um original e importe SRT ou WebVTT UTF-8 em texto simples. Use horários do original, inclusive se já aceitou cortes. A faixa ativa é a do início inclusivo ao fim exclusivo. O arquivo pode ter até 1 MB, 500 blocos e 66 caracteres por fala. As quebras dentro da fala viram espaços. Remova sobreposições e confira a duração antes de importar. Posicionamento externo do VTT não controla o desenho. Mantenha o texto na faixa superior ou inferior. A assinatura tem faixa própria, fora da imagem. Texto, tempos, estilo e posição permanecem editáveis.

Para tentar **Transcrever áudio local em português**, é necessário que a implementação de SpeechRecognition declare disponibilidade local de pt-BR com processLocally e aceite uma trilha Web Audio. O aplicativo não solicita instalação do idioma, microfone ou serviço remoto. A política de permissões bloqueia o microfone. O áudio do arquivo é decodificado localmente e enviado ao reconhecedor em blocos de até quatro segundos. Os intervalos são dos blocos, sem alinhamento por palavra. A análise limita-se a cinco minutos e 100 MB. Pode levar a duração do vídeo. A ausência de resultado, incompatibilidade ou falas longas levam ao aviso para importar legendas ou digitar. Revise antes de substituir legendas existentes. Não há demonstração de reconhecimento positivo nesta máquina.

## Dados do aparelho

- IndexedDB mantém o último vídeo, cortes, legendas, estilo, posição, zoom, número, título e campos reconhecidos do perfil. A base é separada por conta na mesma origem e no mesmo perfil de navegador. Não há sincronização de dispositivos. Trabalhe em uma aba e espere a indicação de salvamento. Navegação privada, quota e limpeza do navegador podem causar perda. O isolamento por conta não criptografa o armazenamento.
- Em **Dados locais**, exporte uma cópia .andre antes de trocar de projeto. O arquivo contém metadados versionados e o próprio vídeo em bytes. Use apenas cópias próprias, em computador pessoal. O arquivo não tem senha nem criptografia. Não o envie pelo chat ou Git. A importação pede confirmação, valida estrutura e metadados da mídia e substitui projeto e perfil em uma transação. A limpeza exige confirmação. Ela não remove downloads externos, preparação da fila nem dados da plataforma.
- O perfil guarda as linhas normalizadas com os campos reconhecidos, sem guardar o CSV ou JSON bruto. A restauração refaz a análise. Os dados de marca da Oficina continuam no fluxo autenticado da rodada 4.

## Fila assistida

Em **Oficina → Preparar publicação manual**, registre legenda, capa, texto alternativo, colaboradores opcionais, privacidade e horário interno opcional. Para carrossel, escolha uma página. Para outra peça, indique o nome da capa autorizada. Nenhuma imagem de capa é transferida. O horário é local, sem fuso ou disparo de tarefa. Os colaboradores são anotações sem convites.

Cada edição grava um rascunho local por ID da peça. A preparação checa campos, formato dos identificadores, aprovação da peça e bloqueios existentes. Confira pessoalmente os metadados adicionais e marque a revisão. Se houver erro, corrija e tente novamente. A mesma chave é atualizada. Mudança da versão ou do hash da aprovação exige nova revisão. Nenhum controle concede aprovação, registra publicação ou aciona calendário. O resultado usa a versão da peça carregada no navegador. Recarregue para conferir mudanças feitas em outra sessão. A preparação local não integra a cópia .andre. Para removê-la, use **Limpar preparação** na própria peça.

## MCP stdio

Inicie python mcp_oficina.py em uma pasta de trabalho pessoal. Planejar, revisar e consultar modelos continuam disponíveis. A análise de referência usa só texto fornecido, até 2.000 caracteres. Listar e ler rascunhos consultam exclusivamente a memória da sessão, pelos IDs criados nela. Não há varredura de diretórios, leitura de arquivos preexistentes ou conexão com o aplicativo.

Para salvar, use cliente confiável que implemente confirmação humana MCP (elicitation/create). Título de até 120 caracteres, texto de até 2.000 e máximo de 20 gravações por sessão. Não inclua dados pessoais ou segredos. Confira o conteúdo apresentado antes de aceitar e marcar o campo de autorização. A confirmação é vinculada a uma solicitação, de uso único. O servidor depende do cliente para apresentar a pergunta ao usuário. Não use cliente com aceitação automática. Sem suporte, recusa, cancelamento ou resposta ausente, não há gravação.

O servidor cria uma pasta nova rascunhos-mcp-* no diretório de execução e arquivos JSON exclusivos com IDs gerados e status rascunho. Em POSIX, diretório 0700 e arquivos 0600. Os arquivos permanecem no disco após encerrar o MCP. A próxima sessão não os lê. A cópia não é criptografada. A ferramenta não aceita caminho, aprovação ou publicação.

## Evidências

| Verificação | Resultado observado |
|---|---|
| Python | 103 casos, 102 aprovados, 0 falhas e 1 ignorado pela skill fora do pacote |
| JavaScript | 13 aprovados, 0 falhas |
| Rodada 3 | CLI do Chromium com SQLite temporário, aprovação, exportação, reinício e 94 ativos sem reenvio |
| Rodada 4 | Controles em 360, 390 e 430 px. Decodificação de WebM VP8, WebM VP9 e MP4 VP9 com áudio Opus |
| Rodada 5 | SRT e VTT, edição e reabertura de aba, rejeição de arquivo inválido, limpeza, restauração e validação da fila sem POST |
| MCP | Processo stdio em pasta temporária com cliente de teste. Recusa, cancelamento, ID incorreto, repetição, tamanho, quantidade e leitura restrita à sessão |

Na rodada 5 o Chromium com toque emulado verificou em 360, 390 e 430 px que os campos e botões da preparação cabiam na tela. A validação incompleta falhou, a correção seguida de clique duplo terminou com uma peça, e os dados e o horário continuaram presentes após recarregar. Nenhum POST de vídeo, perfil ou preparação foi observado. A criação e aprovação da peça de teste ocorreram no servidor local isolado.

A captura da rodada 4, adicionada depois dos testes daquela rodada, fazia falhar test_sem_original_no_pacote. Foi retirada do pacote atual e permanece vinculada ao commit histórico. O teste original foi preservado. Para gerar evidência visual fora do repositório, use o caminho temporário abaixo.

```sh
python -m unittest discover -s tests -v
node --test tests/*.test.js
node --check static/app.js
node --check static/projeto.js
node --check static/local.js
python tools/auditoria_rodada3.py
python tools/auditoria_rodada4.py
CAPTURA_R5=/tmp/fila-mobile.png python tools/auditoria_rodada5.py
git diff --check
```

As provas funcionais requerem Playwright, Chromium, Pillow e FFmpeg/FFprobe na máquina de teste. Não acrescentam dependências ao servidor de produção. Sem teste em celular físico, outros navegadores, Neon ou OAuth real.
