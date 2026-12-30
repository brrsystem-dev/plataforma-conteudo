> **R11–R20** · 178 testes passaram e um foi ignorado. Consulte os comandos e as provas. [Relatório atual](ENTREGA-R11-R20.md). O registro abaixo é histórico.

# Fase zero · 8ceb75b

Na consulta à API e ao Git, main c7c386b tem uma integração exclusiva sem diferença de árvore frente ao ancestral comum. #5 fechado, head 1fc0d9d integrado por 913f5de na R7. #6 draft aberto contra main inclui essa integração e 071340d, seguido de 8ceb75b. Seis commits exclusivos. #7 draft aberto contra main só adiciona o mestre em ef4c6af. Nenhuma R10 remota. Git restore do mestre com blob idêntico 54e78acf2ae891e6e100efc466af3f68afab151e. Comparação com main em evidencias/r10/diff-base.txt (21 arquivos).

Python 3.12.14 com Pillow e psycopg binary, Node 24.22.3. Unittest em 38,373 s, 128 passaram e 1 ignorado (skill externa). Node 14 passaram. Chromium isolado em seis larguras, 84 navegações, 18 capturas em evidencias/r10/ui/antes. Sem estouro horizontal de página ou erro HTTP ou JS observado.

## Falhas reproduzidas antes da edição

- SQLite temporário com sonda artificial de 350 ms. Três 503 após 276, 261 e 256 ms com resultado saudável posterior.
- Dois POST idênticos de conversa com a mesma chave retornaram 200 e criaram duas linhas lógicas.
- Capa criada por preview e salvar sobre AF-004 preservou o ID de origem mas perdeu a trava. Aprovação por outro usuário retornou 200.
- Duas leituras seguidas de escritas independentes perderam a primeira inclusão de projeto. Lock de processo insuficiente.
- Restauração v1 com a segunda miniatura inválida deixou a primeira gravada no destino.

## Implementação e validação

- Saúde, CRM e persistência integrados. Testes focados de saúde (10), CRM (3) e integridade (4, incluindo edição concorrente) estão incluídos na contagem final. Ver SAUDE10, CRM10 e DECISOES-TECNICAS.
- A primeira repetição ampla teve 139 casos Python, uma falha por capturas PNG no checkout e um skip. A regra test_sem_original_no_pacote foi preservada. PNGs passaram para fora da árvore, com PDF no padrão da R8. Nenhuma asserção reduzida.
- Aprovação não titular da capa passou de 200 para 403. A aprovação pelo titular permitiu exportar. A cópia da aprovada, seu refinamento e a derivação manual exigiram nova decisão. Edição obsoleta recebeu 409. A restauração interrompida preservou o estado anterior.
- Nova suíte final com 143 casos Python (142 aprovados, zero falhas, 1 skip) e 14 de Node (todos aprovados). Auditorias de navegador e PostgreSQL isolado em ESTADO-ATUAL.

## Fechamento R6–R8

[Candidata local e provas](FECHAMENTO-R6-R8.md). Deploy e envio externo aguardam autorização.
