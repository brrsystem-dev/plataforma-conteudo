"""Na raiz, execute python tools/auditoria_r10.py antes (ou depois)."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar


def conferir_rotulos(page, url):
    """Somente a resposta do navegador é modificada, nenhum Postgres real."""
    for tipo, pendente, rotulo in (
        ("postgres", False, "Postgres conectado"),
        ("postgres", True, "Infraestrutura pendente"),
        ("desconhecido", False, "Banco não identificado"),
    ):
        def simular(rota):
            resposta = rota.fetch()
            dados = resposta.json()
            dados.update(persistencia=tipo, infraestrutura_pendente=pendente)
            rota.fulfill(response=resposta, json=dados)

        page.route(url + "/api/v1/dashboard", simular, times=1)
        page.reload()
        page.wait_for_selector("[data-aba=af]")
        assert page.inner_text("#persistencia") == rotulo


def medir(browser, url, largura, pasta):
    movel = largura < 768
    page = browser.new_page(viewport=dict(width=largura, height=844 if movel else 1000),
                            is_mobile=movel, has_touch=movel, service_workers="block")
    page.set_default_timeout(6000)
    page.context.add_cookies([dict(url=url, name="sessao",
                                   value=app.criar_sessao(app.EMAIL_ANDRE))])
    falhas = []
    page.on("pageerror", lambda exc: falhas.append(type(exc).__name__))
    page.on("response", lambda r: falhas.append(r.status) if r.status >= 400 else None)

    def local(rota):
        if rota.request.url.startswith(url + "/"):
            return rota.continue_()
        falhas.append("externo")
        rota.abort()

    page.route("**/*", local)
    page.goto(url)
    page.wait_for_selector("[data-aba=af]")
    abas = page.locator("[data-aba]").evaluate_all("els => els.map(e=>e.dataset.aba)")
    assert len(abas) >= 14
    excessos = {}
    for aba in abas:
        page.click(f"[data-aba={aba}]")
        painel = page.locator(f"[data-painel={aba}]")
        painel.wait_for()
        assert painel.inner_text().strip(), aba
        excesso = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        if excesso > 0:
            excessos[aba] = excesso
        if aba in ("af", "local", "conversas"):
            page.evaluate("scrollTo(0,0)")
            page.screenshot(path=pasta / f"{largura}-{aba}.png", animations="disabled")
    if pasta.name == "depois":
        assert page.inner_text("#persistencia") == "SQLite local"
        if largura == 390:
            conferir_rotulos(page, url)
    page.close()
    return dict(largura=largura, abas=abas, excesso_px=excessos, erros=falhas)


CAPTURAS = Path.cwd().parent / "r10-ui"
RELATORIO = Path("evidencias/r10/ui")
LARGURAS = (360, 390, 430, 768, 1366, 1920)


def comparar():
    from reportlab.pdfgen.canvas import Canvas

    pdf = Canvas(str(RELATORIO / "comparacao.pdf"), pagesize=(1200, 790))
    pdf.setTitle("AF Creative Studio | Evidências da Rodada 10")
    for largura in LARGURAS:
        for aba, titulo in (("af", "AF Editorial"), ("conversas", "Conversas"),
                            ("local", "Vídeo e perfil")):
            pdf.setFillColorRGB(.11, .2, .16)
            pdf.rect(0, 714, 1200, 76, fill=1, stroke=0)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.setFont("Helvetica-Bold", 22)
            pdf.drawString(30, 745, f"{titulo}  /  {largura} px")
            pdf.setFont("Helvetica", 14)
            pdf.drawRightString(1170, 745, "RODADA 10    /    Chromium local    /    SQLite de teste")
            pdf.setFillColorRGB(.11, .2, .16)
            pdf.setFont("Helvetica-Bold", 15)
            for x, fase in ((20, "antes"), (620, "depois")):
                pdf.drawCentredString(x + 280, 683, fase.upper())
                imagem = CAPTURAS / fase / f"{largura}-{aba}.png"
                pdf.drawImage(str(imagem), x, 18, width=560, height=648,
                              preserveAspectRatio=True, anchor="n")
            pdf.showPage()
    pdf.save()


def executar(fase):
    pasta = CAPTURAS / fase
    (RELATORIO / fase).mkdir(parents=True, exist_ok=True)
    pasta.mkdir(parents=True, exist_ok=True)
    app.EMAIL_ANDRE = app.EMAILS_AUTORIZADOS
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        server = iniciar(str(Path(tmp) / "teste.db"))
        try:
            url = f"http://127.0.0.1:{server.server_port}"
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            resultados = []
            for largura in LARGURAS:
                dados = medir(browser, url, largura, pasta)
                print(dados, flush=True)
                resultados.append(dados)
            relatorio = dict(chromium=browser.version, telas=resultados)
            (RELATORIO / fase / "medicoes.json").write_text(json.dumps(relatorio, indent=2) + "\n")
            browser.close()
            assert all(not r["excesso_px"] and not r["erros"] for r in resultados)
        finally:
            parar(server)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fase", choices=["antes", "depois", "comparar"])
    fase = parser.parse_args().fase
    if fase == "comparar":
        comparar()
    else:
        executar(fase)
