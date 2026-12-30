# Estúdio gráfico · interface, arte e visão

A nova aba Estúdio gráfico usa a sessão da plataforma e os projetos versionados de /api/v1/projects. Mantém AF Editorial e as peças anteriores em seus fluxos originais. O editor usa Canvas 2D e módulos JavaScript locais. O painel adota a paleta existente, foco visível, campos nativos, regiões de status e navegação por teclado. No desktop a biblioteca fica à esquerda, a prévia ao centro e as propriedades à direita. As consultas de contêiner reorganizam os painéis abaixo de 860 e 630 px.

## Fluxo

1. Abra uma página de retrato, quadrado ou Story. O documento admite até 20 páginas e 64 camadas por página. As quatro direções Paulista, Caderno, Noturno e Terra criam páginas independentes. Os exemplos são textos de partida, sem informações sobre imóveis reais.
2. Edite texto e CTA livremente. Mova a camada por coordenadas, arraste ou use as setas com Shift para deslocar dez pixels. Altere tipografia, alinhamento, negrito, cor, opacidade e dimensões. Reordene camadas e páginas. Trave, oculte, duplique ou remova elementos. Desfazer e refazer usam até 24 estados na memória.
3. Ao selecionar uma foto autorizada, o editor substitui a ilustração urbana desbloqueada ou adiciona uma camada. O documento guarda uma cópia em JPEG rasterizada no navegador, com lado maior limitado a 2560 px. A foto original não é alterada. A leitura local reduz a imagem para 48 × 48, estima luz média ponderada, diferença do canal verde entre amostras e três cores frequentes quantizadas. Esses números não identificam pessoas nem medem qualidade profissional. Toda a caixa fotográfica é protegida. A assinatura é desenhada por último em uma faixa exclusiva de 80 px.
4. Salve o rascunho, confira cada página e confirme a aprovação individual da versão. A prévia denuncia sobreposição sobre texto ou foto, estouro de caixa e página sem conteúdo. Qualquer página com erro impede a confirmação no editor. Baixe a página ativa em PNG ou JPEG. O navegador confere versão e documento devolvidos pelo servidor. A ação não publica.
5. Abra Meus projetos para recuperar ou duplicar uma versão salva. Restaurar cria um novo rascunho e preserva o histórico. A recuperação de edição usa sessionStorage por usuário nesta aba e depende da cota do navegador. Se a versão divergir, a recuperação vira cópia. A cópia do servidor continua necessária.

## Limites

Sem rotação livre, agrupamento, máscaras, recorte inteligente, identificação facial, ZIP de todas as páginas ou serviço externo de imagem. A aprovação cabe ao titular. Ainda é preciso revisar contraste, áreas de interesse, direitos e exatidão semântica. Diferentes navegadores e fontes instaladas podem alterar as medidas tipográficas. As famílias adicionais não substituem as dez do AF Editorial. Não se atribuiu nota de design ou disponibilidade em celular físico.

## Reprodução

Na raiz, execute `node --test tests/editor.test.js` e `python tools/auditoria_editor.py` com Playwright, Chromium, Pillow e ReportLab. O script cria um banco SQLite isolado, usa conta sintética, aceita confirmações apenas no ensaio e bloqueia rede externa. As provas em [editor.json](../evidencias/r13/editor.json) e [editor.pdf](../evidencias/r13/editor.pdf) registram a execução. A comparação de PNG usa a matriz inteira do canvas antes da recarga e os bytes baixados depois da recarga no mesmo Chromium. A imagem sintética laranja de 12 × 12 no roteiro de 390 px testa importação, direitos, análise e persistência, sem representar uma foto de produção.

## Resultado local

As seis larguras 360, 390, 430, 768, 1366 e 1920 passaram em Chromium. Cada uma desenhou 12 combinações de família e formato, detectou a sobreposição de uma camada duplicada e permitiu desfazer. O ensaio criou um documento de duas páginas, salvou, aprovou com conta fictícia do titular, recarregou e baixou o PNG da segunda página idêntico em bytes ao canvas. A edição suspendeu a exportação, a versão 2 ficou em rascunho, restaurar a primeira criou a versão 3 e duplicar gerou outro projeto em rascunho v1. Não foram observados erros de console, respostas HTTP de erro ou estouro horizontal do documento nessas etapas. Os seis testes Node adicionais passaram.
