> **R11–R20** · Faltam renderização completa a 30 FPS, revisão humana e homologação externa. [Relatório atual](ENTREGA-R11-R20.md). O registro abaixo é histórico.

# Pendências verificáveis

1. Antes de integrar, revisar a cadeia #6 e #7 e comparar de novo com main. O mestre é idêntico. Não reaplicar edições divergentes sem revisão. Nenhum merge autorizado.
2. R11 deve medir a espera do lock global durante geração e renderização, paginar o estado, separar repositórios, garantir unicidade no banco e introduzir contratos de versão para clientes antigos. Scripts externos que escrevam estado precisam seguir a mesma transação. Hoje a repetição sem chave não é distinguível de uma nova intenção. Fechar a aba pode perder a chave pendente.
3. Testar Neon, Render, OAuth real e recuperação externa somente com autorização separada. Sem verificação de campo ou multiusuário. Um DNS travado ocupa a única sonda até o retorno. A validade de uma amostra não prevê uma queda subsequente.
4. R12–16 devem ampliar acessibilidade, medir métricas de campo, testar Firefox, WebKit e dispositivos físicos, avaliar originais, personalização e repetição editorial, testar transcrição real e Full HD. Investigar o aviso de DTS não monotônico no áudio WebM VP9. O projeto do aparelho exige cópia própria.
5. Disponibilizar a skill externa se for preciso executar test_skill_cobre_cenarios. A suíte não foi alterada para contornar a ausência.
