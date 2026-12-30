"""Teste da interface com fotos sintéticas, sem dados reais ou acesso externo."""
import base64
import io
import os
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar
from calibrar_af8 import AMOSTRAS, casos


def executar(pw, pasta, url):
    estado = app.estado_padrao()
    ids = []
    for i, amostra in enumerate(AMOSTRAS):
        ativo, _ = app.sincronizar_ativo(app.BANCO,estado,dict(
            arquivo=f"calibracao-{i}.webp",imagem_base64=amostra["webp"],direitos_confirmados=True))
        ids.append(ativo["id"])
    app.BANCO.set("estado",estado)
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = browser.new_page(is_mobile=True,has_touch=True,viewport={"width":390,"height":844})
    p.set_default_timeout(10000)
    p.context.add_cookies([dict(url=url,name="sessao",value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    erros,capturas = [],[]
    p.on("pageerror",lambda e: erros.append(str(e)))
    p.on("requestfailed",lambda r: erros.append(r.failure))
    p.on("response",lambda r: erros.append(r.status) if r.status>=400 else None)
    p.goto(url)

    def abrir():
        p.click("[data-aba=af]")
        p.wait_for_selector("#af-form")

    def clicar_salvar():
        p.click("#af-form [type=submit]")
        p.wait_for_selector("#af-salvar:enabled,#af-aviso:not(:empty)")
        assert p.is_enabled("#af-salvar"),p.inner_text("#af-aviso")
        src = p.locator("#af-previa img").get_attribute("src")
        with p.expect_response("**/api/af/salvar") as res:
            p.click("#af-salvar")
        item = res.value.json()["estado"]["pecas"][-1]
        p.wait_for_selector(f'[data-af-id="{item["id"]}"]')
        return item,base64.b64decode(src.split(",")[1])

    for largura,indice in [(360,0),(390,3),(430,9)]:
        p.set_viewport_size({"width":largura,"height":844})
        abrir()
        dados = list(casos())[indice][2]
        dados["foto"] = ids[indice//3]
        assert p.locator("#af-form [name=familia] option").count() == 11
        for k in ("foto","familia","estilo"):
            p.select_option(f"#af-form [name={k}]",dados[k])
        for k in ("titulo","sub","cta","cor","zoom"):
            p.fill(f"#af-form [name={k}]",str(dados[k]))
        for j,v in enumerate(dados["area"]):
            p.fill(f"#af-form [name=a{j}]",str(v))
        assert p.evaluate("""()=>document.documentElement.scrollWidth<=innerWidth &&
            [...document.querySelectorAll('#af-form input,#af-form select,#af-form textarea,#af-form button')].every(
            x=>x.getBoundingClientRect().left>=-1 && x.getBoundingClientRect().right<=innerWidth+1)""")
        if os.getenv("CAPTURA_AF"):
            capturas.append(Image.open(io.BytesIO(p.locator("#af-form").screenshot(style=".sidebar{visibility:hidden}"))).convert("RGB"))
        inicial,_ = clicar_salvar()
        assert inicial["arte"]["af3"]==dados and inicial["status"]=="rascunho"
        p.locator("[data-af-id] img").evaluate_all(
            "imgs=>Promise.all(imgs.map(i=>{i.loading='eager';return i.decode()}))")
        p.reload()
        abrir()
        p.click(f'[data-af-editar="{inicial["id"]}"]')
        assert p.input_value("#af-form [name=familia]")==dados["familia"]
        assert p.input_value("#af-form [name=cor]")==dados["cor"]
        dados["cta"]="Ver mais opções"
        p.fill("#af-form [name=cta]",dados["cta"])
        copia,preview = clicar_salvar()
        assert copia["arte"]["af3"]==dados and copia["derivada_de"]==inicial["id"]
        card = p.locator(f'[data-af-id="{copia["id"]}"]')
        assert card.locator("[data-af-png]").is_disabled()
        p.locator("[data-af-id] img").evaluate_all(
            "imgs=>Promise.all(imgs.map(i=>{i.loading='eager';return i.decode()}))")
        card.locator("[data-status=aprovada]").click()
        p.wait_for_selector(f'[data-af-png="{copia["id"]}"]:enabled')
        with p.expect_download() as baixar:
            card.locator("[data-af-png]").click()
        nome = baixar.value.suggested_filename
        assert nome.startswith(dados["familia"]+"-")
        arquivo = pasta/nome
        baixar.value.save_as(arquivo)
        assert arquivo.read_bytes()==preview and Image.open(arquivo).size==(1080,1350)
        assert card.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        if os.getenv("CAPTURA_AF"):
            capturas.append(Image.open(io.BytesIO(card.screenshot(style=".sidebar{visibility:hidden}"))).convert("RGB"))
        print(largura,dados["familia"],"edição, recarga, aprovação e PNG idêntico à prévia OK",flush=True)
    assert not erros,erros
    if capturas:
        capturas[0].save(os.environ["CAPTURA_AF"],save_all=True,append_images=capturas[1:],resolution=90)
    browser.close()


if __name__=="__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        server = iniciar(str(Path(tmp)/"af.db"))
        try:
            executar(pw,Path(tmp),f"http://127.0.0.1:{server.server_port}")
        finally:
            parar(server)
