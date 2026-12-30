# Saúde e recuperação na R10

## Contrato HTTP

- `GET /livez` responde 200 se o servidor consegue atender HTTP. Não consulta o banco.
- `GET /readyz` e `GET /healthz` têm o mesmo contrato. Retornam 200 com persistência e versão do schema confirmadas. Uma dependência válida a partir de 250 ms recebe o estado `lento`. Falta de confirmação, configuração inválida, falha ou expiração retornam 503. O Render continua usando `/healthz`.
- Os campos públicos mostram estágio, persistência, versão do schema, espera dentro do handler, duração e idade da sonda desde o início, validade e recuperação observada. As respostas usam `no-store`. Não há URL do banco, erro bruto, conta ou registro de cliente. O status HTTP serve para monitoramento. Escritas e exportações mantêm a validação direta.

Após validar a configuração obrigatória, o processo abre a porta, imprime o log imediato e dispara a primeira sonda. Um temporizador por processo pede nova medição a cada 15 segundos. Requisições concorrentes compartilham uma única sonda em andamento. A espera HTTP pela medição dura até 650 ms. Uma amostra bem-sucedida ainda não consumida, por exemplo após partida fria ou tempo de espera excedido, pode atender a próxima leitura dentro de 3 s contados desde o início da verificação. Depois há nova consulta. Uma falha substitui o sucesso anterior e permite uma tentativa nova já na próxima leitura.

Postgres conserva 2 s para conexão e 1500 ms por instrução da sonda e preparação do schema. DNS ou driver travado pode ocupar a sonda até retornar. A aplicação continua respondendo 503 sem empilhar outras sondas. Uma medição iniciada há 3 s ou mais não habilita prontidão mesmo que termine com sucesso. Uma amostra recente não prevê quedas ocorridas desde sua coleta. Os limites são por processo e não limitam o número total de conexões HTTP do servidor.

## Evidência local

Em `8ceb75b`, três requisições HTTP em loopback, cada uma após a conclusão da medição anterior, com atraso de 350 ms antes de executar `Banco.saude` em SQLite temporário, retornaram 503 em 276, 261 e 256 ms. Cada verificação concluiu com sucesso depois da resposta.

Na R10, com a mesma latência simulada, três respostas 200 em estado lento registraram sondas de 351, 352 e 352 ms e esperas internas de 352, 352 e 353 ms. Uma falha simulada de conexão retornou 503 com estado `conexao`. Retirando a falha, o próximo GET respondeu 200, `pronto`, `recuperado=true`, sonda de 1 ms. As medidas anteriores incluem transporte local, enquanto as novas esperas são do handler.

Para repetir os casos, na raiz com o ambiente Python do projeto ativo:

```sh
PYTHONPATH=tests python -m unittest -v test_health10 test_deploy.DeployTest test_pacote.TestHttpOAuth.test_healthz_degradado_sem_postgres_e_escrita_bloqueada
```

Os testes usam HTTP local, SQLite descartável e simulações em memória de resolução bloqueada, consulta travada, erros SQL e conexão Postgres. Não houve teste com DNS remoto, Neon, Render ou indisponibilidade real. O ciclo periódico usa intervalo reduzido no teste. A validade é exercitada também envelhecendo a medição artificialmente.
