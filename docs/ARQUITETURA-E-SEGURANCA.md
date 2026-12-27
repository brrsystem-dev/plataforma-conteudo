# Arquitetura e Segurança — Plataforma do André

> **Escopo:** documento de QA/documentação. Não altera código, não publica nada.
> **Regras vigentes:** André é o primeiro usuário; comercialização só depois.
> Nada aqui promete aprovação de financiamento, viralização ou resultado comercial.
> **Data de referência:** 26/12/2026 (America/Sao_Paulo).

---

## 1. Arquitetura local atual (o que existe / o que se exige dela)

Estado assumido nesta fase: **uso local, um usuário (André), publicação manual.**

```
[André no navegador]
        │
        ▼
[Painel local] ──► [Registro de tentativas]  (antes de gerar)
        │                     │
        │                     ▼
        ├──────────► [Gate de compliance 9 itens + testes adversariais]
        │                     │  (bloqueia = não gera / não libera)
        │                     ▼
        ├──────────► [Motor local determinístico]  (padrão, offline)
        │                     │  opcional, identificado:
        │                     ▼
        │            [Adaptador Ollama local]  (registra que foi usado)
        │                     │
        │                     ▼
        └──────────► [Artefato + prova no painel] ──► [André revisa]
                                                            │
                                                            ▼
                                              [Publicação MANUAL pelo André]
                                                            │
                                                            ▼
                                    [CTA único WhatsApp rastreável]
                                                            │
                                                            ▼
                                    [Conversa → lead → visita (registro)]
```

Princípios que a arquitetura local deve cumprir (critério de QA):

1. **Tentativa antes da geração:** id, horário, entrada, motor escolhido, estado por etapa. Sem registro, não há geração.
2. **Idempotência:** mesma chave de tentativa não duplica peça.
3. **Determinismo local:** motor padrão reproduzível e sem dependência de serviço externo/sessão de terceiros. Ollama é adaptador opcional, sempre identificado na prova da peça.
4. **Compliance como trava, não aviso:** frase que promete financiamento (ex.: “Seu financiamento já está certo.”) bloqueia. Revisão humana do André continua obrigatória antes de publicar.
5. **Prova visível:** artefato, entrada, motor, resultado do gate e histórico ficam consultáveis na sessão do André.
6. **CTA único rastreável:** um caminho para WhatsApp, com palavra-chave/origem registrada, para medir conversa → lead → visita sem inventar atribuição.
7. **Família fictícia identificada:** Carlos, Sandra, Duda e Bob são personagens fictícios; peças públicas dizem isso. Sem foto/logo oficiais, a peça não finge ser material oficial final.
8. **Dados locais mínimos:** guardar só o necessário para operar a semana e medir conversa/lead/visita; nada de coletar dado de lead “porque um dia pode servir”.

### Limites honestos da arquitetura local

- Um usuário, uma máquina/sessão: sem concorrência, sem recuperação de conta, sem acesso de equipe.
- Backup é responsabilidade manual nesta fase (ver §3).
- Motor determinístico gera com previsibilidade, mas com teto criativo menor que modelos externos — troca consciente por confiabilidade e prova.
- Publicação manual significa: sem agendamento garantido, sem postagem automática, sem métrica automática das redes.

---

## 2. Caminho comercial (o que seria necessário — não está pronto)

Comercializar para outros corretores MCMV exige, no mínimo:

### 2.1 Autenticação e contas
- Cadastro/login com senha forte + recuperação segura; idealmente 2FA.
- Sessões com expiração, revogação e registro de acesso.
- Papéis: corretor (dono), eventual assistente, admin da plataforma — com permissão mínima por papel.
- Nenhuma senha em texto puro; hash moderno (ex.: Argon2/bcrypt) e segredos fora do código.

### 2.2 Transporte e exposição
- **TLS em tudo** (HTTPS válido, HSTS), sem painel administrativo exposto sem proteção.
- Cabeçalhos de segurança, proteção contra CSRF/XSS/injeção, rate limiting em login e geração.
- Domínio, certificado e renovação automatizados e monitorados.

### 2.3 Isolamento entre corretores (multi-tenant)
- Cada corretor só vê suas peças, tentativas, leads e métricas — isolamento testado, não presumido.
- Chaves/arquivos por tenant; nenhum ID previsível vazando dado alheio.
- Teste adversário obrigatório: usuário A tentando acessar artefato/lead de B deve falhar e ficar registrado.

### 2.4 LGPD e dados pessoais
- Base legal e finalidade claras para dados de leads (nome, telefone/WhatsApp, interesse em imóvel).
- Consentimento quando aplicável, minimização, retenção definida e descarte.
- Direitos do titular: acesso, correção, exclusão; canal de contato do controlador.
- Registro de tratamento, política de privacidade e termos em linguagem clara.
- Atenção especial: conversa de WhatsApp e dado financeiro (renda, FGTS, score) são sensíveis na prática — coletar o mínimo, nunca prometer aprovação, nunca compartilhar sem base legal.
- Subprocessadores (hospedagem, e-mail, analytics) listados; nenhum dado de lead vendido ou usado para treinar modelo sem base e transparência.

### 2.5 Backup e recuperação
- Backup automático, cifrado, fora da máquina principal, com retenção definida.
- **Teste de restauração** periódico: backup nunca restaurado é hipótese, não backup.
- Plano de incidente: quem avisa quem, em quanto tempo, o que se comunica aos corretores/leads.

### 2.6 Monitoramento e operação
- Logs de tentativa/erro sem vazar dado pessoal; alerta para falha de geração, fila travada e erro de compliance.
- Métricas operacionais (taxa de falha por etapa, tempo de geração) separadas de métricas comerciais (conversa/lead/visita).
- Atualizações de dependências e correções de segurança com rotina, não “quando der”.
- Suporte definido: canal, horário, tempo de resposta — sem prometer o que uma pessoa só não cumpre.

### 2.7 Compliance de conteúdo em escala
- Gate versionado: cada mudança de regra tem teste adversário novo (frases proibidas e variações).
- Trilha de auditoria: quem gerou, qual motor, qual versão do gate, quem aprovou/publicou.
- CRECI/identificação do corretor nas peças conforme regra aplicável; revisão jurídica antes de vender.

---

## 3. O que NÃO está pronto para produção

| Item | Estado honesto |
|---|---|
| Autenticação multiusuário | Não pronto — fase é André, uso local |
| TLS / domínio público | Não é o desenho atual; obrigatório antes de expor |
| Isolamento entre corretores | Não existe ainda; sem isso, não há SaaS |
| LGPD completa (política, retenção, direitos, registro) | Não pronta para terceiros |
| Backup automático + restauração testada | Não comprovado |
| Monitoramento/alertas 24h | Não existe nesta fase |
| Publicação automática/agendamento nas redes | Não — publicação é manual, por decisão |
| Prova de geração em um toque na sessão do usuário | P0 histórico; só fecha com registro visível na sessão do André/cliente exigente |
| Logo/foto oficiais do André | Faltando |
| Suporte, cobrança, termos comerciais | Não existem; comercialização é depois da validação |

**Frase de QA para não esquecer:** vender antes de fechar isolamento, LGPD, backup testado e prova de geração seria vender o problema que o cliente exigente já apontou — só que para estranhos, com dado pessoal no meio.

---

## 4. Ordem recomendada (sem pular etapa)

1. Fechar P0 local: tentativa registrada, idempotência, prova no painel, gate adversário.
2. Validar 30 dias com o André (ver `PLANO-VALIDACAO-30-DIAS.md`).
3. Só então desenhar multi-tenant: auth, TLS, isolamento, LGPD, backup, monitoramento.
4. Piloto fechado com poucos corretores, com termos claros e suporte limitado declarado.
5. Comercialização ampla apenas com operação que aguente falha sem perder dado nem prometer o que não cumpre.
