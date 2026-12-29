"""Chromium local e SQLite descartável. CAPTURA_R7 define o PDF de evidências."""
import os
import shutil
import tempfile
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar


def verificar(browser, url):
    tel = browser.new_page(viewport={"width": 390, "height": 850}, is_mobile=True, has_touch=True)
    tel.set_default_timeout(8000)
    tel.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    erros, capturas, posts = [], [], []
    tel.on("pageerror", lambda e: erros.append(str(e)))
    tel.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
    mock = "https://www.gov.br/fixture-r7"
    consultas = []

    def interceptar(rota):
        req = rota.request
        if req.url.startswith(url+"/"):
            return rota.continue_()
        if req.url == mock:
            consultas.append(req.all_headers())
            return rota.fulfill(status=200, content_type="text/html",
                                headers={"Access-Control-Allow-Origin": "*"},
                                body="<main><p>Confira o trajeto antes de escolher o apartamento.</p></main>")
        erros.append("externo")
        rota.abort()

    tel.route("**/*", interceptar)
    tel.goto(url)
    painel = tel.locator("[data-painel=estrategia]")

    def abrir():
        tel.click("[data-aba=estrategia]")
        assert painel.is_visible(), erros

    def aba(n):
        tel.click(f"[data-passo='{n}']")

    def salvar(form):
        with tel.expect_response("**/api/estrategia/" + form):
            tel.click(f"#r7-{form} [type=submit]")
        tel.wait_for_selector("#r7-aviso:not(:empty)")
        if form == "perfil":
            assert "salvos" in tel.inner_text("#r7-aviso"), tel.inner_text("#r7-aviso")
        else:
            assert "Rascunhos" in tel.inner_text("#r7-aviso"), tel.inner_text("#r7-aviso")

    def capturar(seletor):
        if os.getenv("CAPTURA_R7"):
            # Recorte do componente sem a barra fixa sobreposta. Medições usam a tela normal.
            img = tel.locator(seletor).screenshot(style=".sidebar{visibility:hidden}")
            capturas.append(Image.open(BytesIO(img)).convert("RGB"))

    def estado():
        return app.BANCO.get("estado", {})

    abrir()
    assert "insuficientes" in painel.inner_text()
    assert tel.locator(".r7-insights article").count() == 3
    nome = "#r7-perfil [name=nome]"
    assert tel.input_value(nome) == "André Fernandes"
    assert "capital" in tel.input_value("#r7-perfil [name=territorio]")
    tel.fill(nome, "Perfil temporário")
    tel.click("#r7-padrao")
    assert tel.input_value(nome) == "André Fernandes"
    tel.fill("#r7-perfil [name=publico]", "Quem paga aluguel")
    tel.fill("#r7-perfil [name=pilares]", "Mobilidade\nPrimeiro imóvel\nOrçamento")
    salvar("perfil")
    tel.reload()
    abrir()
    assert tel.input_value("#r7-perfil [name=publico]") == "Quem paga aluguel"
    assert tel.input_value("#r7-perfil [name=pilares]").startswith("Mobilidade")
    tel.fill(nome, "Descartar")
    tel.click("#r7-perfil [type=reset]")
    assert tel.input_value(nome) == "André Fernandes"
    print("Perfil, estratégia, restaurar e recarregar OK", flush=True)
    for largura in (360, 390, 430):
        tel.set_viewport_size({"width": largura, "height": 850})
        for i in range(4):
            aba(i)
            assert tel.evaluate("document.documentElement.scrollWidth<=innerWidth"), (largura, i)
            assert painel.evaluate("""e=>[...e.querySelectorAll('input,button,textarea,select')].every(
                x=>!x.offsetWidth || (x.getBoundingClientRect().left>=-1 && x.getBoundingClientRect().right<=innerWidth+1))"""), (largura, i)
            if i == (360, 390, 430).index(largura):
                capturar(f"#r7-{['perfil','semana','fonte'][i]}")
        print(largura, "px, quatro telas OK", flush=True)
    aba(1)
    assert tel.locator("#r7-pautas li").count() == 5
    salvar("semana")
    pecas = estado()["pecas"]
    assert len(pecas) == 5 and all(p["status"] == "rascunho" and not p["data"] and
                                  not p["creci_na_peca"] and len(p["referencias"]) == 2 for p in pecas)
    assert not estado()["calendario"]["aprovado"]
    assert pecas[0]["estrategia"]["pilar"] == "Mobilidade"
    assert "Confira a legenda" in tel.inner_text(".r7-insights")
    print("Cinco rascunhos e insights com e sem dados OK", flush=True)
    doc = browser.new_page()
    doc.set_content("<p>Confira o trajeto antes de escolher o apartamento.</p>")
    pdf = doc.pdf()
    doc.close()
    for tipo, fonte in [("Texto", "Nota autorizada"), ("URL", "https://example.org/visita"), ("URL", mock), ("PDF", "nota.pdf")]:
        aba(2)
        tel.select_option("#r7-fonte [name=tipo]", tipo)
        trecho = "Confira o trajeto antes de escolher o apartamento."
        if tipo == "PDF":
            n = len(posts)
            tel.set_input_files("#r7-arquivo", dict(name=fonte, mimeType="application/pdf", buffer=pdf))
            tel.click("#r7-ler")
            tel.wait_for_selector("#r7-aviso:not(:empty)")
            assert trecho in tel.input_value("#r7-fonte [name=trecho]"), (tel.inner_text("#r7-aviso"), erros)
            assert len(posts) == n
            capturar("#r7-fonte")
        else:
            tel.fill("#r7-fonte [name=referencia]", fonte)
            if tipo == "URL":
                tel.click("#r7-url")
                tel.wait_for_selector("#r7-aviso:not(:empty)")
            if fonte == mock:
                assert tel.input_value("#r7-fonte [name=trecho]") == trecho
                assert len(consultas) == 1 and not {"cookie","authorization","referer"}.intersection(consultas[0])
            else:
                tel.fill("#r7-fonte [name=trecho]", trecho)
        salvar("fonte")
        p = estado()["pecas"][-1]
        assert fonte in p["roteiro"] and trecho in p["roteiro"] and "não foram verificadas" in p["direcao"]
        print(tipo, "citado com limite OK", flush=True)
    # Aprovação individual em fixture descartável, sem publicação.
    alvo = pecas[0]["id"]
    with patch.object(app, "EMAIL_ANDRE", app.EMAILS_AUTORIZADOS):
        tel.evaluate("id=>api('/api/pecas/status',{id,status:'aprovada'})", alvo)
    antes = estado()["pecas"]
    assert antes[0]["status"] == "aprovada"
    tel.reload()
    abrir()
    aba(3)
    tel.select_option("#r7-refinar [name=id]", alvo)
    tel.fill("#r7-refinar [name=titulo]", "Como comparar dois bairros?")
    tel.click("#r7-refinar [type=submit]")
    tel.wait_for_selector("#r7-diff button")
    assert antes == estado()["pecas"]
    capturar("#r7-diff")
    tel.click("#r7-diff button")
    tel.wait_for_selector("#r7-aviso details")
    depois = estado()["pecas"]
    assert antes == depois[:-1] and depois[-1]["status"] == "rascunho" and depois[-1]["derivada_de"] == alvo
    dados = estado()
    dados["pecas"].append(dict(id="fixture", titulo="Revisão de teste", legenda="Aprovação garantida"))
    app.BANCO.set("estado", dados)
    tel.reload()
    abrir()
    assert "Revisão de teste" in tel.inner_text(".r7-insights")
    capturar(".r7-insights")
    assert not erros, erros
    print("Prévia sem escrita, confirmação, aprovada preservada, URL simulada sem acesso externo OK")
    if capturas:
        capturas[0].save(os.environ["CAPTURA_R7"], save_all=True, append_images=capturas[1:], resolution=90)


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        server = iniciar(str(Path(tmp)/"r7.db"))
        try:
            verificar(pw.chromium.launch(executable_path=shutil.which("chromium")),
                      f"http://127.0.0.1:{server.server_port}")
        finally:
            parar(server)
