"""Prova local com Playwright, Chromium e FFmpeg. Sem dados ou perfis externos."""
import array
import os
import json
import subprocess
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import sync_playwright

from auditoria_rodada3 import iniciar, parar, app


def amostra(destino):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=240x320:rate=24:duration=4", "-f", "lavfi", "-i",
                    "sine=frequency=440:duration=4", "-af", "volume=enable='between(t,1,2.4)':volume=0",
                    "-c:a", "libopus", "-c:v", "libvpx", "-threads", "2", "-deadline", "realtime",
                    str(destino)], check=True)


def validar(arquivo):
    dados = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                               "-of", "json", str(arquivo)]))
    streams = {s["codec_type"]: s for s in dados["streams"]}
    assert (streams["video"]["width"], streams["video"]["height"]) == (540, 960)
    base = ["ffmpeg", "-loglevel", "error", "-i", str(arquivo)]
    audio = array.array("h", subprocess.check_output(base + ["-ac", "1", "-ar", "8000", "-f", "s16le", "-"]))
    assert max(audio) > 1000
    tempo = len(audio)/8000
    assert 2.2 < tempo < 3.6, tempo
    imagem = subprocess.check_output(base + ["-ss", "0.5", "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    assert len(imagem) == 540*960
    assert max(imagem[20*540:130*540]) > 180
    assert max(imagem[780*540:870*540]) > 180
    assert max(imagem[890*540:950*540]) > 180
    print(arquivo.suffix, streams["video"]["codec_name"], streams["audio"]["codec_name"],
          "540x960", round(tempo, 2), "s de áudio decodificado", flush=True)


def testar(pw, pasta, porta):
    video = pasta/"original.webm"
    amostra(video)
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                            has_touch=True, device_scale_factor=1)
    url = f"http://127.0.0.1:{porta}"
    page.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    page.set_default_timeout(10000)
    erros, posts = [], []
    page.on("pageerror", lambda e: erros.append(str(e)))
    page.on("request", lambda r: posts.append(r.method) if r.method == "POST" else None)
    page.goto(url)
    page.click("[data-aba=local]")
    page.set_input_files("#fonte-video", video)
    page.click("#detectar")
    page.wait_for_selector("#detectar:enabled")
    print(page.inner_text("#aviso-local"), flush=True)
    assert page.locator("#pausas>div").count() == 1
    for acao, estado in [("Recusar","recusado"),("Aceitar","aceito"),("Restaurar","sugerido"),("Aceitar","aceito")]:
        page.get_by_role("button", name=acao, exact=True).click()
        assert estado in page.inner_text("#pausas")
    page.fill("#titulo-video", "Visita ao imóvel")
    page.fill("#parte-video", "4")
    page.fill("#zoom", "1.25")
    page.click("#adicionar")
    page.fill(".fala", "Primeira frase")
    page.fill(".fala", "São Paulo")
    page.fill(".de", "0.2")
    page.fill(".ate", "1.05")
    page.select_option("#tipo-legenda", "ouro")
    page.select_option("#faixa", "topo")
    for nome, conteudo in [("perfil.csv", "tema;gancho;salvos\nVisita;Como?;10\nRota;Qual?;2"),
                           ("perfil.json", '[{"tema":"Visita","gancho":"Como?","salvos":10},{"tema":"Rota","salvos":2}]')]:
        page.set_input_files("#perfil-arquivo", dict(name=nome, mimeType="text/plain", buffer=conteudo.encode()))
        page.wait_for_selector("#analise section")
        assert "Visita" in page.inner_text("#analise")
    page.fill("#cursor", "0.5")
    page.wait_for_timeout(400)
    for largura in (360,390,430):
        page.set_viewport_size({"width": largura, "height": 844})
        assert page.evaluate("""() => [...document.querySelectorAll('[data-painel=local] button, [data-painel=local] input, canvas, [data-painel=local] select')]
          .every(e=>e.getBoundingClientRect().right<=innerWidth+1 && e.getBoundingClientRect().left>=0)""")
        print("Controles visíveis em", largura, flush=True)
        if largura == 390 and os.getenv("CAPTURA_R4"):
            page.locator('[data-painel="local"] .grade-2 > article').screenshot(path=os.environ["CAPTURA_R4"])
    opcoes = page.locator("#formato-local option").all_text_contents()
    print(opcoes, flush=True)
    assert opcoes
    for i in range(len(opcoes)):
        page.select_option("#formato-local", index=i)
        with page.expect_download(timeout=18000) as resultado:
            page.click("#gravar")
        arq = pasta/resultado.value.suggested_filename
        resultado.value.save_as(arq)
        validar(arq)
    assert not posts and not erros, (posts, erros)
    page.click("[data-aba=oficina]")
    page.click("#plano details summary")
    page.fill("#plano [name=pilares]", "Mobilidade\nOrçamento")
    page.click("#salvar-regras")
    page.wait_for_selector("#regras-status:not(:empty)")
    page.reload()
    page.click("[data-aba=oficina]")
    assert page.input_value("#plano [name=pilares]") == "Mobilidade\nOrçamento"
    browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        pasta = Path(tmp)
        servidor = iniciar(str(pasta/"isolado.db"))
        try:
            testar(pw, pasta, servidor.server_port)
        finally:
            parar(servidor)
