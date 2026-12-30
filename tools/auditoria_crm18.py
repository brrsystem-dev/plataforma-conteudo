"""Reenvio após perda real da resposta no navegador. Apenas loopback e SQLite temporário."""
import json
import shutil
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar


def auditar(browser, url):
    p = browser.new_page(viewport=dict(width=390, height=844), is_mobile=True)
    p.set_default_timeout(10000)
    p.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    posts, rotas, captura, erros = [], [], [], []
    p.on("pageerror", lambda exc: erros.append(type(exc).__name__))

    def local(route):
        if not route.request.url.startswith(url+"/"):
            return route.abort()
        path = route.request.url[len(url):]
        if path.startswith("/api/"):
            rotas.append(path)
        if path == "/api/v1/crm/conversations" and route.request.method == "POST":
            r = route.fetch(max_redirects=0)
            assert r.status == 200
            assert not ({"estado", "base", "biblia"} & r.json().keys())
            posts.append(r.json())
            if len(posts) == 1:
                return route.abort()
            return route.fulfill(response=r)
        route.continue_()

    p.route("**/*", local)
    p.goto(url)
    for i in range(3):
        if i == 1:
            p.reload()
        p.click("[data-aba=conversas]")
        p.fill("#form-conversa [name=nome]", "Fixture")
        rotas.clear()
        p.click("#form-conversa [type=submit]")
        if i == 0:
            p.wait_for_selector("#conv-pendente")
        else:
            p.wait_for_selector("#form-conversa [type=submit]:enabled")
            assert not p.evaluate("sessionStorage.getItem('crm-intencao-v1')")
        assert rotas == ["/api/v1/crm/conversations"], rotas
        assert len(app.BANCO.get("estado", {})["conversas"]) == [1, 1, 2][i]
        captura.append(dict(operacao=i+1, rotas=list(rotas), total=posts[i]["resultados"]["conversas"]))
    p.locator(".form-conv [name=etapa]").first.select_option("proposta")
    rotas.clear()
    p.locator(".form-conv [type=submit]").first.click()
    p.wait_for_selector(".form-conv[data-revisao='2']")
    assert rotas == ["/api/v1/crm/conversations/atualizar"]
    captura.append(dict(operacao="edição", rotas=rotas))
    ids = [resp["conversa"]["id"] for resp in posts]
    assert ids[0] == ids[1] != ids[2]
    assert [resp["duplicado_evitado"] for resp in posts] == [False, True, False]
    assert not erros
    return dict(chromium=browser.version, largura=390, rede=captura, erros_js=erros)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = iniciar(str(Path(tmp)/"crm.db"))
        try:
            with pw.chromium.launch(executable_path=shutil.which("chromium")) as browser:
                print(json.dumps(auditar(browser,f"http://127.0.0.1:{server.server_port}"),indent=2))
        finally:
            parar(server)
