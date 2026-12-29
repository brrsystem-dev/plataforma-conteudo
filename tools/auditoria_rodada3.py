"""Auditoria funcional local. Executar da raiz com Python, Pillow, Playwright e Chromium."""
import hashlib
import os
import secrets
import shutil
import sys
import tempfile
import threading
from collections import Counter
from http.server import ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path.cwd()))
os.environ.update(AMBIENTE="teste", PUBLIC_HOST="", DATABASE_URL="",
                  EMAILS_AUTORIZADOS="teste@example.invalid", PLATAFORMA_SEGREDO=secrets.token_hex(32))
import app


def arquivo(nome, cor):
    buf = BytesIO()
    Image.new("RGB", (12, 12), cor).save(buf, "PNG")
    return dict(name=nome, mimeType="image/png", buffer=buf.getvalue())


def iniciar(db, porta=0):
    app.BANCO = app.Banco("", caminho=db)
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), app.App)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor


def parar(servidor):
    servidor.shutdown()
    servidor.server_close()


def auditar(pw, db):
    server = iniciar(db)
    porta = server.server_port
    url = f"http://127.0.0.1:{porta}"
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 390, "height": 850})
    page.set_default_timeout(6000)
    posts = Counter()
    erros = []
    falhas = []

    def conferir(nome, ok):
        print(nome, "OK" if ok else "FALHOU", flush=True)
        if not ok:
            falhas.append(nome)

    def duplo(seletor):
        page.locator(seletor).first.evaluate("b => {b.click(); b.click()}")

    def enviar(itens):
        page.set_input_files("[name=arquivos]", itens)
        duplo("#lote-enviar")
        page.wait_for_selector("#lote-enviar:enabled", timeout=45000)

    def galeria():
        page.reload()
        page.click("[data-aba=imagens]")

    def estado():
        return app.BANCO.get("estado", {})

    def rota(r):
        if r.request.method == "POST":
            caminho = urlsplit(r.request.url).path
            posts[caminho] += 1
            if caminho == "/api/ativos/lote" and posts[caminho] == 2:
                return r.abort()
        r.continue_()

    page.route("**/api/**", rota)
    page.on("pageerror", lambda e: erros.append(type(e).__name__))
    try:
        page.goto(url)
        page.wait_for_selector("#login .paulista-cena")
        page.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
        page.reload()
        page.wait_for_selector(".hero-main .paulista-cena")
        cenas = page.locator(".paulista-cena").evaluate_all("ss => ss.map(s=>Array.from(s.querySelectorAll('text'),t=>t.textContent))")
        conferir("Paulista login e Hoje", cenas == [["MASP", "AV. PAULISTA"]]*2)
        page.click("[data-aba=criar]")
        page.fill("#form-peca [name=titulo]", "Visita em São Paulo")
        duplo("#form-peca button")
        aprovar = "[data-painel=criar] [data-status=aprovada]"
        page.wait_for_selector(aprovar)
        duplo(aprovar)
        exportar = "[data-painel=criar] [data-exportar]:enabled"
        page.wait_for_selector(exportar)
        downloads = []
        page.on("download", lambda d: downloads.append(d))
        duplo(exportar)
        page.wait_for_timeout(900)
        conferir("Salvar e aprovar uma vez", posts["/api/pecas"] == posts["/api/pecas/status"] == 1)
        conferir("Exportar uma vez", posts["/api/pecas/exportar"] == len(downloads) == 1)
        page.click("[data-aba=oficina]")
        page.fill("#plano [name=tema]", "Primeiro imóvel")
        page.fill("[data-kit=fundo]", "#345678")
        page.select_option("#plano [name=quantidade]", "3")
        duplo("#plano button.primario")
        page.wait_for_selector("#retorno:not(:empty)")
        conferir("Gerar uma vez, três rascunhos", posts["/api/oficina/plano"] == 1 and len(estado()["pecas"]) == 4)
        ids = [p["id"] for p in estado()["pecas"]]
        parar(server)
        server = iniciar(db, porta)
        page.reload()
        page.click("[data-aba=oficina]")
        conferir("Reinício e fila", page.input_value("[data-kit=fundo]") == "#345678" and
                 page.input_value("#plano [name=tema]") == "Primeiro imóvel" and
                 sorted(page.locator("[data-painel=oficina] [data-detalhe]").evaluate_all("bs=>bs.map(b=>b.dataset.detalhe)")) == sorted(ids))
        page.click("[data-aba=imagens]")
        lote = [arquivo(f"{n}.png", cor) for n, cor in enumerate(("red","blue","green"))]
        enviar(lote)
        conferir("Interrupção após dois", len(estado()["ativos"]) == 2)
        galeria()
        enviar(lote)
        conferir("Retomar somente terceiro", posts["/api/ativos/lote"] == 3 and len({a["id"] for a in estado()["ativos"]}) == 3)
        galeria()
        novo = arquivo("0.png", "yellow")
        enviar([novo])
        salvo = next(a for a in estado()["ativos"] if a["arquivo"] == "0.png")
        conferir("Arquivo alterado não pode ser marcado como sincronizado indevidamente",
                 salvo["original_sha256"] == hashlib.sha256(novo["buffer"]).hexdigest() or
                 "conflito" in page.inner_text("#lote-erros").lower())
        galeria()
        enviar([dict(lote[0], name="invalido.png", buffer=b"invalido"),
               dict(lote[0], name="ruim.png", buffer=b"x"), arquivo("valido.png","blue")])
        conferir("Dois inválidos não ocultam erros nem bloqueiam o próximo", page.locator("#lote-erros li").count() == 2 and
                 any(a["arquivo"] == "valido.png" for a in estado()["ativos"]))
        galeria()
        enviar([arquivo("igual.png","blue"), arquivo("IGUAL.PNG","red")])
        conferir("Colisão de nomes sinalizada", "nome" in page.inner_text("#lote-status").lower() and
                 not any(a["arquivo"].lower() == "igual.png" for a in estado()["ativos"]))
        galeria()
        completos = lote + [arquivo("valido.png", "blue")] + [
            arquivo(f"extra-{i}.png", (i, 30, 40)) for i in range(90)]
        antes = posts["/api/ativos/lote"]
        enviar(completos)
        ativos = estado()["ativos"]
        conferir("94 itens, somente 90 novos", len(ativos) == len({a["id"] for a in ativos}) == 94
                 and posts["/api/ativos/lote"] - antes == 45)
        galeria()
        antes = posts["/api/ativos/lote"]
        enviar(completos)
        conferir("Repetir 94 sem reenvio", estado()["ativos"] == ativos and posts["/api/ativos/lote"] == antes)
        galeria()
        enviar([arquivo("avatar.png", "red")])
        galeria()
        titulo = page.locator("[data-painel=imagens] h3").first.inner_text()
        barra = page.locator("[data-painel=imagens] progress").first
        conferir("Capacidade da galeria com avatar", "(95/95)" in titulo and
                 barra.get_attribute("max") == "95" and barra.get_attribute("value") == "95")
        enviar([arquivo("excedente.png", "green")])
        conferir("Excedente recusado sem perder ativos", len(estado()["ativos"]) == 95 and
                 "Limite de 95" in page.inner_text("#lote-erros"))
        conferir("Sem exceções JS", not erros)
        if falhas:
            raise AssertionError(falhas)
    finally:
        browser.close()
        parar(server)


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        auditar(pw, str(Path(tmp)/"auditoria.db"))
