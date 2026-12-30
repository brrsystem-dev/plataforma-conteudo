> **R11–R20** · Comece pela paridade entre a linha do tempo e o MP4 local. Confira a base do PR #9. [Relatório atual](ENTREGA-R11-R20.md). O registro abaixo é histórico.

# Continuidade

1. Conferir AGENTS.md e o escopo autorizado pelo proprietário. Consultar ESTADO-ATUAL, PROGRESSO, MEMORIA-DO-PROJETO, DECISOES-TECNICAS, SAUDE10, CRM10 e PENDENCIAS.
2. Executar git status -sb, git fetch origin e git log --oneline --decorate -8. Conferir os PRs #6 e #7 e o draft da branch engenharia/andre-r10-estabilidade. A base do draft é engenharia/andre-r9-deploy. Verificar se mudou antes de escolher a base seguinte. Não presumir integração na main.
3. Reproduzir a suíte de ESTADO-ATUAL e a auditoria de interface isolada. PNGs ficam fora do Git. Revisar os testes de autorização por versão, a recuperação do CRM e os quatro projetos após reinício.
4. Quando autorizado, iniciar R11 pelo custo da leitura integral de /api/state e da seção crítica de gravação. Extrair persistência e contratos gradualmente, com migração e reversão em banco descartável. Usar o roadmap e as seções 10 a 14 do mestre.
