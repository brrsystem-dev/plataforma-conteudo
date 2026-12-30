"""Teste isolado e reproduzível. Requer Chromium, Playwright, FFmpeg e Pillow."""
from pathlib import Path
import json
import argparse
import tempfile
import shutil
import subprocess
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, iniciar, parar, arquivo


def executar(*cmd):
    return subprocess.check_output(cmd, timeout=50)


def verificar(saida):
    info = json.loads(executar("ffprobe","-v","error","-show_streams","-show_packets",
        "-show_entries","packet=stream_index,dts_time:stream=index,codec_name,codec_type,width,height",
        "-of","json",saida))
    resultado = {}
    for s in info["streams"]:
        pts = [float(p["dts_time"]) for p in info["packets"] if p["stream_index"]==s["index"] and "dts_time" in p]
        assert len(pts)>10 and sorted(pts)==pts, (s["codec_type"],pts)
        resultado[s["codec_type"]] = dict(codec=s["codec_name"],inicio=pts[0],fim=pts[-1],pacotes=len(pts))
        if s["codec_type"]=="video":
            assert (s["width"],s["height"])==(1080,1920)
    v,a = resultado["video"],resultado["audio"]
    assert abs(v["fim"]-a["fim"])<.35 and abs(v["inicio"]-a["inicio"])<.35, resultado
    assert abs(v["fim"]-3.5)<.65, resultado
    executar("ffmpeg","-v","error","-xerror","-i",saida,"-f","null","-")
    return resultado


def testar(pasta, servidor, fps):
    app.EMAIL_ANDRE = app.EMAILS_AUTORIZADOS
    fonte = pasta/"original.webm"
    executar("ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=480x640:rate=30",
        "-f","lavfi","-i","anoisesrc=color=pink:amplitude=0.1:seed=14","-t","4",
        "-c:v","libvpx","-threads","2","-deadline","realtime","-c:a","libopus",fonte)
    url = f"http://127.0.0.1:{servidor.server_port}"
    destino = Path("evidencias/r16") if fps==24 else Path("evidencias/r16/alvo30")
    destino.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--disable-gpu", "--disable-dev-shm-usage"])
        p = b.new_page(viewport={"width":1366,"height":960},service_workers="block")
        p.context.add_cookies([dict(url=url,name="sessao",value=app.criar_sessao(app.EMAIL_ANDRE))])
        p.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url+"/") else r.abort())
        falhas=[]
        p.on("pageerror",lambda e:falhas.append(str(e)))
        p.set_default_timeout(12000)
        p.goto(url)
        p.click("[data-aba=local]")
        p.set_input_files("#fonte-video",fonte)
        p.wait_for_selector("#gravar:enabled")
        p.fill("#titulo-video","Projeto de teste")
        p.set_input_files("#foto-video",arquivo("capa.png","teal"))
        p.wait_for_selector("#remover-foto:enabled")
        p.set_input_files("#arquivo-legendas",dict(name="fala.srt",mimeType="text/plain",
            buffer=b"1\n00:00:00,000 --> 00:00:02,000\nTeste local"))
        p.wait_for_selector(".fala")
        p.fill("#corte-de","2.3")
        p.fill("#corte-ate","2.8")
        p.click("#cortar-video")
        p.select_option("#largura-video","1080")
        p.select_option("#fps-video",str(fps))
        p.select_option("#bits-video","3")
        p.select_option("#fade-video","0.25")
        p.locator("#salvo-local").filter(has_text="Salvo neste navegador").wait_for()
        p.reload()
        p.click("[data-aba=local]")
        p.wait_for_selector("#gravar:enabled")
        assert p.input_value(".fala")=="Teste local"
        assert p.input_value("#fade-video")=="0.25"
        assert p.is_enabled("#remover-foto")
        assert "aceito" in p.inner_text("#pausas")
        p.click("#detectar")
        p.wait_for_selector("#detectar:enabled")
        assert "aceito" in p.inner_text("#pausas")
        pico=p.inner_text("#pico-video")
        p.click("#transcrever")
        p.wait_for_selector("#transcrever:enabled")
        fala=p.inner_text("#fala-status")
        for largura in [360,390,430,768,1366,1920]:
            p.set_viewport_size(dict(width=largura,height=900))
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), largura
        p.set_viewport_size(dict(width=1366,height=960))
        p.locator("#quadro").evaluate("e=>e.scrollIntoView({block:'start'})")
        from PIL import Image
        from io import BytesIO
        Image.open(BytesIO(p.screenshot())).convert("RGB").save(destino/"editor.pdf")
        p.click("#gravar")
        p.wait_for_selector("#parar:enabled")
        p.click("#parar")
        p.wait_for_selector("#gravar:enabled")
        assert "cancelada" in p.inner_text("#aviso-local")
        if p.locator('#formato-local option[value="video/webm;codecs=vp9,opus"]').count():
            p.select_option("#formato-local","video/webm;codecs=vp9,opus")
        with p.expect_download(timeout=35000) as captura:
            p.click("#gravar")
        saida=pasta/"saida.webm"
        captura.value.save_as(saida)
        assert not falhas, falhas
        resultado = dict(versao=b.version,validacao=p.inner_text("#aviso-local"),pico=pico,
            fala=fala,formatos=p.locator("#formato-local option").all_text_contents(),prova=verificar(saida))
        print(resultado)
        (destino/"medicao.json").write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n")
        shutil.copyfile(saida,destino/"montagem.webm")
        b.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fps",type=int,choices=[24,30],default=30)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as pasta:
        servidor=iniciar(str(Path(pasta)/"teste.db"))
        try:
            testar(Path(pasta),servidor,args.fps)
        finally:
            parar(servidor)
