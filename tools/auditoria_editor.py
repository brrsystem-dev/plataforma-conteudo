"""Chromium isolado. Na raiz execute python tools/auditoria_editor.py."""
import base64
import json
import shutil
import tempfile
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas
from auditoria_rodada3 import app, iniciar, parar, arquivo, sync_playwright


def medir(browser, url, largura, temp, pdf):
    altura = 844 if largura < 768 else 1000
    p = browser.new_page(viewport=dict(width=largura, height=altura),
                         is_mobile=largura < 768, has_touch=largura < 768,
                         service_workers="block")
    p.set_default_timeout(8000)
    p.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAIL_ANDRE))])
    erros = []
    p.on("dialog", lambda d: d.accept())
    p.on("pageerror", lambda e: erros.append(type(e).__name__))
    p.on("console", lambda m: erros.append("console") if m.type == "error" else None)
    p.on("response", lambda r: erros.append(r.status) if r.status >= 400 else None)

    def local(r):
        if r.request.url.startswith(url + "/"):
            return r.continue_()
        erros.append("externo")
        r.abort()
    p.route("**/*", local)

    def acao(nome):
        p.click(f'[data-ed="{nome}"]')
        p.wait_for_selector(".studio:not([inert])")
        assert not p.locator("#ed-note.error").count(), p.inner_text("#ed-note")

    p.goto(url)
    p.click("[data-aba=editor]")
    p.wait_for_selector("#ed-canvas")
    largura_efetiva = p.evaluate("innerWidth")
    assert largura_efetiva == largura
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    falhas = p.evaluate("""()=> [1080,1350,1920].flatMap(height=>
      Object.keys(Estudio.themes).flatMap(name=>Estudio.paint(document.createElement("canvas"),
        {...Estudio.initial(),pages:[Estudio.page(name,height)],height},0,new Map())))""")
    assert not falhas, falhas
    p.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    foto = temp / f"{largura}.png"
    p.screenshot(path=foto, animations="disabled")
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(20, 755, f"Editor por camadas   /   {largura} x {altura} px")
    pdf.drawImage(str(foto), 12, 16, width=1176, height=718, preserveAspectRatio=True)
    pdf.showPage()
    p.fill("#ed-title", f"Ensaio {largura}")
    p.fill('[data-prop="text"]', "Uma rua\npara conhecer")
    acao("clone")
    assert "cobre texto" in p.inner_text("#ed-qa")
    acao("undo")
    acao("theme-Caderno")
    acao("copy")
    acao("back")
    acao("remove")
    acao("page-1")
    if largura == 390:
        p.check("#ed-rights")
        p.set_input_files("#ed-image", arquivo("teste.png", "orange"))
        p.wait_for_selector("#ed-fields small")
        assert "Luz média" in p.inner_text("#ed-fields")
    acao("save")
    assert "Rascunho" in p.inner_text("#ed-status")
    assert p.is_disabled("[data-ed=download]")
    assert not p.is_disabled("[data-ed=approve]"), p.inner_text("#ed-qa")
    acao("approve")
    assert "Aprovado" in p.inner_text("#ed-status")
    original = p.evaluate('document.querySelector("#ed-canvas").toDataURL()')
    p.reload()
    p.click("[data-aba=editor]")
    acao("list")
    p.locator("#ed-files button", has_text=f"Ensaio {largura}").click()
    p.wait_for_selector(".studio:not([inert])")
    assert "Aprovado" in p.inner_text("#ed-status"), p.inner_text("#ed-note")
    acao("page-1")
    with p.expect_download() as out:
        acao("download")
    assert out.value.path().read_bytes() == base64.b64decode(original.split(",")[1])
    acao("layer-2")
    p.fill('[data-prop="text"]', "Edição")
    assert p.is_disabled("[data-ed=download]")
    acao("save")
    assert p.inner_text("#ed-status") == "Rascunho · v2"
    acao("history")
    acao("restore-1")
    assert p.inner_text("#ed-status") == "Rascunho · v3"
    acao("duplicate")
    assert p.inner_text("#ed-status") == "Rascunho · v1"
    p.close()
    assert not erros, erros
    return dict(largura=largura, altura=altura, erros=erros, combinacoes=12,
                png_igual=True, restaurada=3, copia_rascunho=True, foto=largura == 390)


def main():
    destino = Path("evidencias/r13")
    destino.mkdir(exist_ok=True, parents=True)
    app.EMAIL_ANDRE = app.EMAILS_AUTORIZADOS
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        s = iniciar(tmp + "/editor.db")
        try:
            url = f"http://127.0.0.1:{s.server_port}"
            b = pw.chromium.launch(executable_path=shutil.which("chromium"))
            pdf = Canvas(str(destino / "editor.pdf"), pagesize=(1200,790))
            pdf.setTitle("AF Creative Studio | Editor gráfico")
            rel = {"chromium": b.version, "ensaios":[]}
            for w in (360,390,430,768,1366,1920):
                resultado = medir(b, url, w, Path(tmp), pdf)
                print(resultado, flush=True)
                rel["ensaios"].append(resultado)
            b.close()
            pdf.save()
            (destino / "editor.json").write_text(json.dumps(rel, indent=2) + "\n")
        finally:
            parar(s)


if __name__ == "__main__":
    main()
