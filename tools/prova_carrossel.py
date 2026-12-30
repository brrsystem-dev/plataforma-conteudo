"""Exercita aprovação e download reais em Chromium contra SQLite temporário."""
import base64
import hashlib
import io
import shutil
import tempfile
import zipfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar

destino = Path("evidencias/fechamento/carrossel.zip")


def testar(url, pw):
    app.EMAIL_ANDRE = app.EMAILS_AUTORIZADOS
    estado = app.estado_padrao()
    peca = app.peca_p2_001()
    peca["arte"].update(modelo="passos", kit=app.carrossel.PADRAO)
    estado["pecas"] = [peca]
    app.BANCO.set("estado", app.normalizar_estado(estado))
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width":390, "height":844})
    page.set_default_timeout(8000)
    page.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAIL_ANDRE))])
    page.on("pageerror", lambda e: print(str(e)))
    page.on("response", lambda r: print(r.status, r.url.split("/")[-1]) if r.status >= 400 else None)
    page.goto(url)
    page.click("[data-aba=criar]")
    lote = page.locator("[data-lote-png]:visible").first
    assert lote.is_disabled()
    page.locator('[data-status="aprovada"]:visible').first.click()
    with page.expect_download() as d:
        lote.click()
    d.value.save_as(destino)
    miniaturas = []
    with zipfile.ZipFile(destino) as z:
        nomes = [f"{i:02}.png" for i in range(1, len(peca["paginas"])+1)]
        assert z.testzip() is None and z.namelist() == nomes + ["legenda.txt"]
        assert z.read("legenda.txt").decode() == peca["legenda"]
        hashes = set()
        for nome in nomes:
            dados = z.read(nome)
            im = Image.open(io.BytesIO(dados))
            assert im.format == "PNG" and im.size == (1080, 1350)
            assert len(im.convert("RGB").getcolors(1000000)) > 10
            src = base64.b64encode(dados).decode()
            miniaturas.append(f'<img width="300" height="375" src="data:image/png;base64,{src}">')
            svg = app.arte_pagina_svg(peca, len(hashes))
            esperado = page.evaluate("""async svg => {
                const img = new Image();
                img.src = "data:image/svg+xml;base64," + svg;
                await img.decode();
                const c = document.createElement("canvas");
                c.width = 1080;
                c.height = 1350;
                c.getContext("2d").drawImage(img, 0, 0);
                return c.toDataURL().split(",")[1];
            }""", base64.b64encode(svg).decode())
            assert src == esperado, nome
            digest = hashlib.sha256(dados).hexdigest()
            print(nome, im.size, digest)
            hashes.add(digest)
        assert len(hashes) == len(nomes)
        print("Ordem, pixels de cada página, CRC, dimensões, distinção e legenda UTF-8 exata OK")

    prova = browser.new_page(viewport={"width": 924, "height": 770})
    prova.set_content('<body style="display:grid;grid-template-columns:repeat(3,300px);gap:4px">' + "".join(miniaturas))
    prova.screenshot(path=str(destino.with_suffix(".png")))
    browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        servidor = iniciar(tmp + "/dados.db")
        try:
            testar(f"http://127.0.0.1:{servidor.server_port}", pw)
        finally:
            parar(servidor)
