"""PYTHONPATH=tools python tools/homologacao20.py. Chromium isolado do exterior."""
import json
import shutil
import tempfile
from pathlib import Path
from auditoria_rodada3 import app, iniciar, parar, sync_playwright
from auditoria_r10 import medir
from backend import editorial_local as local
import estrategia

OUT = Path("evidencias/r20")
OUT.mkdir(parents=True, exist_ok=True)


def calibrar():
    biblia=app.carregar_base()["biblia"]
    lotes=[]
    for i,tema in enumerate(local.TEMAS):
        for f in local.FORMATOS:
            p=local.criar(dict(tema=tema,publico=list(local.PUBLICOS)[i%6],formato=f),{},biblia)
            assert not app.avaliar_compliance(dict(p,origem="oficina"))["bloqueios"]
            lotes.append(p)
    (OUT/"campanhas.json").write_text(json.dumps(lotes,ensure_ascii=False,indent=2)+"\n")
    series={}
    for grupo in local.PUBLICOS:
        estado=app.normalizar_estado({"marca":{"publico":grupo}})
        itens=app.calendario_itens(estado)
        lotes=[p for k in estrategia.semanas(itens) for p in estrategia.semana(estado,itens,biblia,k)]
        series[grupo]=dict(roteiros=len(lotes),titulos=len({p["titulo"] for p in lotes}),
                         aberturas_antigas=sum("Hoje o assunto" in p["roteiro"] for p in lotes),
                         bloqueadas=sum(bool(app.avaliar_compliance(p)["bloqueios"]) for p in lotes))
    (OUT/"personalizacao.json").write_text(json.dumps(series,ensure_ascii=False,indent=2)+"\n")


def campanha(browser,url):
    page=browser.new_page(viewport=dict(width=390,height=844))
    page.context.add_cookies([dict(url=url,name="sessao",value=app.criar_sessao(app.EMAIL_ANDRE))])
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url+"/") else r.abort())
    erros=[]
    page.on("pageerror",lambda exc:erros.append(type(exc).__name__))
    page.on("response",lambda r:erros.append(r.status) if r.status>=400 else None)
    page.on("console",lambda m:erros.append("console") if m.type=="error" else None)
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    page.click("[data-aba=estrategia]")
    page.get_by_text("Laboratório de campanhas",exact=True).click()
    page.select_option("#campanha-local [name=publico]","Autônomo")
    page.select_option("#campanha-local [name=estilo]","exemplo")
    page.click("#comparar-campanha")
    page.wait_for_selector("#alternativas-campanha article")
    assert page.locator("#alternativas-campanha article").count()==2
    assert not app.BANCO.get("estado",{}).get("pecas")
    page.click("#campanha-local [type=submit]")
    page.click("[data-preferencia]")
    page.wait_for_selector("text=Esquecer preferência")
    page.reload()
    page.click("[data-aba=estrategia]")
    page.get_by_text("Laboratório de campanhas",exact=True).click()
    assert "Preferida · exemplo" in page.locator("#campanha-local").inner_text()
    page.click("[data-preferencia]")
    page.wait_for_selector("text=Preferir esta abertura")
    page.click("[data-aba=biblioteca]")
    page.wait_for_selector("#biblia [data-usar-biblia]")
    assert page.evaluate("D.base.biblia.length")==720
    page.click("[data-aba=editor]")
    def executar(acao):
        page.click(f'[data-ed="{acao}"]',timeout=8000)
        page.wait_for_selector(".studio:not([inert])")
        assert not page.locator("#ed-note.error").count(),page.inner_text("#ed-note")
    executar("campaigns")
    page.locator("#ed-files button").first.click()
    page.wait_for_selector(".studio:not([inert])")
    executar("save")
    assert page.is_disabled("[data-ed=download]")
    executar("approve")
    assert "Aprovado" in page.inner_text("#ed-status")
    with page.expect_download() as dl:
        executar("download")
    from PIL import Image
    with Image.open(dl.value.path()) as img:
        assert img.size==(1080,1350)
        img.convert("RGB").save(OUT/"capa-campanha.pdf",resolution=144)
    print("Campanha → editor → aprovação → download 1080x1350 OK",flush=True)
    assert not erros,erros
    page.screenshot(path=str(Path(tmp)/"biblioteca.png"))
    page.close()


if __name__=="__main__":
    calibrar()
    app.EMAIL_ANDRE=app.EMAILS_AUTORIZADOS
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server=iniciar(str(Path(tmp)/"teste.db"))
        try:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"))
            url=f"http://127.0.0.1:{server.server_port}"
            campanha(browser,url)
            print("Campanha, preferência, recarga, revogação e 720 itens OK",flush=True)
            resultados=[]
            pasta=Path(tmp)/"depois"
            pasta.mkdir()
            for w in (320,360,375,390,412,430,768,1024,1366,1440,1920):
                r=medir(browser,url,w,pasta)
                print(w,len(r["abas"]),r["erros"],r["excesso_px"],flush=True)
                resultados.append(r)
            browser.close()
            (OUT/"navegacao.json").write_text(json.dumps(resultados,indent=2)+"\n")
            assert all(not r["erros"] and not r["excesso_px"] for r in resultados)
        finally:
            parar(server)
