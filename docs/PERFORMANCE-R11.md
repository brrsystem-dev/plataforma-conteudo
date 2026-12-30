# Desempenho local

Execute PYTHONPATH=tools python tools/medir11.py em cada checkout usando o mesmo script. Rodadas sequenciais na mesma máquina, com dados sintéticos. [Antes](../evidencias/r11/antes.json) em a68af02 e [depois](../evidencias/r11/depois.json) com contagens SQL acumuladas por amostra, CPU, recursos estáticos e tempos individuais.

| Operação | Mediana anterior → atual (ms) | P95 anterior → atual (ms) | Bytes da última resposta |
|---|---|---|---|
| Painel, state → dashboard |69,13 → 6,27|104,15 → 8,57|1.296.190 → 139.585|
| Conversa, legado → v1 |8,18 → 10,56|13,24 → 13,82|27.127 → 2.861|
| Atualizar peça |9,23 → 11,56|14,39 → 16,68|45.782 → 47.907|
| Prévia AF |377,14 → 388,27|—|991.257 → 991.257|
| Exportar |412,64 → 413,46|—|992.912 → 992.912|
| Projetos v1 |— → 6,84|— → 9,19|— → 177|

As operações gráficas de prévia e exportação tiveram só três amostras. A redução de 89,2% no corpo inicial decorre do carregamento posterior da Bíblia. O painel abriu em 1.266 ms contra 1.422 ms, com dez requisições contra oito. O CRM durante uma renderização com atraso artificial de 400 ms levou 13,77 ms contra 810,81 ms. Ambos são ensaios únicos. A menor contenção coincide com a retirada da renderização da transação. A gravação isolada de conversas e peças e a prévia ficaram mais lentas nesta execução. Repetir com perfis SQL antes de atribuir causa.

[Escala](../evidencias/r11/escala.txt) cobre 10 a 1.000 projetos em SQLite e PostgreSQL, 30 leituras por cenário, conflitos de versão e restauração de 1.001 projetos. Os resultados não estimam capacidade de produção.
