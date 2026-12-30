# AF Creative Studio · entrega parcial das rodadas 11 a 20

[PR #9](https://github.com/brrsystem-dev/plataforma-conteudo/pull/9) em rascunho. A branch engenharia/andre-r11-arquitetura reúne as rodadas para testar a jornada compartilhada. Base engenharia/andre-r10-estabilidade em a68af02 (#8 sobre #6). Referência do #7. Commits c72a436 para aplicação, 0b18d4f para vídeo e 52f5645 para homologação. Consulte o PR para o head e o diff atualizados. Nenhuma publicação, alteração de produção ou contratação de serviço.

## Escopo e limites por rodada

| Rodada | Mudança observada | Limite ou próximo teste |
|---|---|---|
|11|O servidor concentrava persistência e renderização. backend/database.py e projects.py separam banco e versões. Edições concorrentes devolvem conflito. A prévia libera o CRM e revalida direitos ao salvar.|Continuam rotas legadas em app.py. Medir custo de escrita e paginar versões.|
|12|static/app.js carrega a Bíblia sob demanda. Nova aba de estúdio, mantendo HTML e JS atuais.|Faltam revisão assistiva completa e comparação em aparelhos físicos.|
|13|static/editor.js adiciona Canvas multipágina, camadas, histórico, recuperação, duplicação e PNG/JPEG por versão. Ensaio com foto sintética compara exportação após recarga.|Máscaras avançadas e exportação conjunta de páginas pendentes.|
|14|backend/editorial_local.py e estrategia.py combinam regras, recuperação lexical e antirrepetição. A amostra mede títulos únicos entre 60 roteiros por público.|Diversidade de títulos não mede naturalidade ou precisão factual.|
|15|Quatro temas no editor complementam os modelos AF. Campanha transfere texto e família ao rascunho.|Comparar hierarquia, contraste, corte e assinatura por tema e formato com André.|
|16|static/local.js e projeto.js permitem montagem. tools/fila_video.py processa cortes em MP4 local.|A fila não renderiza o projeto completo. WebM no navegador ficou perto de 9 FPS e a tentativa a 30 excedeu o tempo. Transcrição pt-BR indisponível no teste.|
|17|O editor extrai paleta, luminância e contraste da foto. A assinatura usa faixa reservada.|Sem reconhecimento facial, segmentação ou integração automática de todas as mídias. Conferir rostos manualmente.|
|18|backend/crm.py e crm_repo.py associam atendimento e versão, filtram dados de ensaio e evitam duplicação concorrente.|O agregado legado permanece. Uso pessoal com contas autorizadas.|
|19|static/estrategia.js oferece comparação A/B com ordem aleatória e preferência opcional revogável. Ensaio cobre 12 temas, quatro formatos e seis públicos.|Sem treinamento, avaliação cega humana ou conversão real medida.|
|20|Chromium percorreu 15 abas em 11 larguras de 320 a 1920 px. Em 390 px, campanha, edição, aprovação e download 1080 × 1350 passaram.|Homologação local parcial. Faltam outros navegadores, OAuth real e validação externa.|

## Regressão e reprodução

| Suíte | Casos | Aprovados | Falhas | Ignorados |
|---|---:|---:|---:|---:|
|Python inicial|143|142|0|1|
|Node inicial|14|14|0|0|
|[Python final](../evidencias/r20/python.txt)|154|153|0|1|
|[Node final](../evidencias/r20/node.txt)|25|25|0|0|

Em ambiente isolado, execute python -m unittest discover -s tests -v e node --test tests/*.test.js. Verifique cada JS com node --check. A skill externa de test_skill_cobre_cenarios está fora do pacote. Durante a integração foram corrigidos sombreamento de variável no painel e simulação de transação após extração do banco. Uma execução seletiva importou a aplicação antes da configuração sintética. A descoberta completa passou. A verificação visual passou a aguardar um elemento visível para respeitar a CSP.

Para reproduzir o [fluxo](../evidencias/r20/fluxo.txt), use PYTHONPATH=tools python tools/homologacao20.py com Playwright e Chromium. Consulte [amostras editoriais](../evidencias/r20), [editor](../evidencias/r13), [vídeo](../evidencias/r16), [CRM](../evidencias/r18) e [medições](PERFORMANCE-R11.md). A carga foi sintética. FFmpeg e PostgreSQL locais são necessários para as provas específicas. Sem API paga. Custos futuros de hospedagem e armazenamento não foram estimados.

## Segurança e continuidade

Preservar aprovação individual por versão, bloqueio do calendário, CRECI apenas por comando explícito, direitos de imagem, texto exato, família, CTA e cores livres. Não transportar aprovação ao derivar. Evitar originais privados em evidências. Antes de implantação futura, ensaiar restauração isolada do banco e cópia separada de mídia local. Seguir [migração e reversão](BANCO-E-MIGRACOES.md), [contratos](APIS.md) e [arquitetura proposta](ARQUITETURA-ALVO.md).

Prioridade técnica imediata é ligar a linha do tempo ao processamento por quadros, validar legendas e sobreposições e comparar prévia e MP4 com áudio. Manter a aprovação manual antes de qualquer uso externo.
