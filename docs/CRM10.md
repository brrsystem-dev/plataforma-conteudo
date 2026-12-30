# CRM • Rodada 10

No head `8ceb75b`, dois POSTs autenticados em `/api/conversas` com o mesmo JSON
`{"nome":"Fixture","palavra_chave":"SIMULAR","chave_idempotencia":"r10-op-1"}`
no SQLite temporário retornaram 200 e 200. A lista passou de um para dois IDs distintos.
O código antigo verificava apenas a rota de teste e o formulário comum não enviava chave.

## Contrato

A interface reserva um UUID por intenção antes do envio. Somente a chave fica no
`sessionStorage` da aba, inclusive após recarga. Em caso de dúvida, confira a lista,
preencha os mesmos dados e reenvie. Para outro atendimento, use “Iniciar outra
interação” se o aviso estiver visível. Depois da confirmação a chave é liberada.
Se o armazenamento estiver bloqueado, o envio falha antes do POST. Fechar a aba
pode descartar a chave. Outros clientes devem persistir a própria chave.

Clientes HTTP devem informar `chave_idempotencia` (1–80 caracteres ASCII, letras,
números e `._:-`). A ausência continua aceita por compatibilidade com clientes
antigos, sem garantia de idempotência no CRM comum. Uma chave fornecida inválida
retorna 400. Na ferramenta pessoal a chave é única por intenção dentro da lista
real ou fictícia. A primeira criação responde com a conversa, estado e
`duplicado_evitado=false`. Repetir o mesmo JSON (ordem dos campos indiferente)
recupera o registro atual, mesmo editado, com `duplicado_evitado=true`. Outro
conteúdo na mesma chave retorna 409. O digest SHA-256 do JSON inicial inclui a
chave. A edição preserva ambos. Registros antigos com chave e sem digest são
recuperados pela chave, sem comparação do pedido. Duplicações anteriores ficam
preservadas para revisão manual. A métrica legada de suspeita por nome e palavra
permanece separada da regra de criação de novos registros.

## Verificação local

`python -m unittest discover -s tests -p 'test_crm10.py' -v` passou nos três casos.
Com dois processos e transação SQLite, quatro POSTs (mesma chave nos dois processos,
depois duas chaves novas) deixaram três IDs. Também passaram quatro threads, reinício,
edição, colisão, minimização e isolamento. Não houve ensaio em Postgres real.

Chromium 156.0.8078.79, 390 × 844, SQLite temporário. O primeiro POST persiste e
o navegador perde a resposta. Após recarga, reenvio e nova interação com dados
iguais, observamos 1 → 1 → 2 registros. A primeira tentativa do roteiro encontrou
bloqueio de `wait_for_function` pela CSP. O roteiro abaixo espera o botão habilitado
e preserva a política de segurança. Executar na raiz com Playwright, Chromium e Pillow.

```bash
PYTHONPATH=tools python - <<'PY'
from auditoria_rodada3 import app, iniciar, parar, tempfile, Path, sync_playwright, shutil
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    server = iniciar(str(Path(tmp) / 'crm.db'))
    try:
        url = f'http://127.0.0.1:{server.server_port}'
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        p = browser.new_page(viewport=dict(width=390, height=844), is_mobile=True)
        p.set_default_timeout(5000)
        p.context.add_cookies([dict(url=url, name='sessao',
                                    value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
        posts = []
        def local(route):
            if not route.request.url.startswith(url + '/'):
                return route.abort()
            if route.request.url == url + '/api/conversas' and route.request.method == 'POST':
                r = route.fetch(max_redirects=0)
                assert r.status == 200
                posts.append(r.json())
                if len(posts) == 1:
                    return route.abort()
                return route.fulfill(response=r)
            route.continue_()
        p.route('**/*', local)
        p.goto(url)
        for i in range(3):
            if i == 1:
                p.reload()
            p.click('[data-aba=conversas]')
            p.fill('#form-conversa [name=nome]', 'Fixture')
            p.click('#form-conversa [type=submit]')
            if i == 0:
                p.wait_for_selector('#conv-pendente')
            else:
                p.wait_for_selector('#form-conversa [type=submit]:enabled')
                assert not p.evaluate("sessionStorage.getItem('crm-intencao-v1')")
            assert len(app.BANCO.get('estado', {})['conversas']) == [1,1,2][i]
        ids = [resp['conversa']['id'] for resp in posts]
        assert ids[0] == ids[1] != ids[2]
        assert [resp['duplicado_evitado'] for resp in posts] == [False, True, False]
        print(browser.version, 'CRM 390px OK: 1, 1, 2')
        browser.close()
    finally:
        parar(server)
PY
```
