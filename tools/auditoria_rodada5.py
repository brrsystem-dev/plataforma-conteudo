"""Chromium isolado com IndexedDB, mídia sintética e SQLite temporário."""
import os
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect
from auditoria_rodada3 import iniciar, parar, app
from auditoria_rodada4 import amostra


def testar(pw, pasta, porta):
    amostra(pasta/"original.webm")
    url = f"http://127.0.0.1:{porta}"
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    contexto = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    contexto.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    erros, envios = [], []
    contexto.on("request", lambda r: envios.append(r.method) if r.method == "POST" else None)

    def abrir():
        page = contexto.new_page()
        page.on("pageerror", lambda e: erros.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.set_default_timeout(10000)
        page.goto(url)
        page.click("[data-aba=local]")
        page.wait_for_selector("#fonte-video:enabled")
        return page

    def salvo():
        expect(p.locator("#salvo-local")).to_have_text("Salvo neste navegador.")

    def entrada(nome, dados):
        return dict(name=nome, mimeType="text/plain", buffer=dados.encode())

    def verificar():
        p.wait_for_selector("#tocar:enabled")
        assert p.input_value("#titulo-video") == "Projeto de teste"
        assert p.input_value("#parte-video") == "3"
        assert p.input_value("#zoom") == "1.2"
        assert "aceito" in p.inner_text("#pausas")
        assert p.input_value("#tipo-legenda") == "ouro"
        assert p.input_value("#faixa") == "topo"
        assert p.input_value(".fala") == "Fala revisada"
        assert float(p.input_value(".de")) == .125
        assert "Bairro" in p.inner_text("#analise")

    p = abrir()
    p.set_input_files("#fonte-video", pasta/"original.webm")
    p.click("#detectar")
    p.click("#pausas button:first-of-type")
    p.fill("#titulo-video", "Projeto de teste")
    p.fill("#parte-video", "3")
    p.fill("#zoom", "1.2")
    p.click("#transcrever")
    expect(p.locator("#fala-status")).to_contain_text("SRT/VTT", timeout=30000)
    assert not p.locator(".fala").count()
    print("Fallback pt-BR sem legenda inventada", flush=True)
    for nome, texto, fala in [
        ("teste.srt", "1\n00:00:00,100 --> 00:00:01,000\nOlá", "Olá"),
        ("teste.vtt", "WEBVTT\n\n00:00.100 --> 00:01.000\nBem-vindo", "Bem-vindo")]:
        p.set_input_files("#arquivo-legendas", entrada(nome,texto))
        expect(p.locator(".fala")).to_have_value(fala)
    p.fill(".fala","Fala revisada")
    p.fill(".de","0.125")
    p.select_option("#tipo-legenda","ouro")
    p.select_option("#faixa","topo")
    p.set_input_files("#perfil-arquivo",entrada("perfil.csv","tema;salvos\nBairro;0"))
    expect(p.locator("#analise")).to_contain_text("Bairro")
    salvo()
    p.close()
    p = abrir()
    verificar()
    print("Reabertura de aba preservou mídia, edição e perfil", flush=True)
    p.click("#armazenamento summary")
    with p.expect_download() as arq:
        p.click("#backup-local")
    copia = pasta/"backup.andre"
    arq.value.save_as(copia)
    p.set_input_files("#restaurar-local",entrada("invalido.andre","inválido"))
    expect(p.locator("#salvo-local")).to_contain_text("Falha")
    verificar()
    with p.expect_navigation():
        p.click("#limpar-local")
    p.click("[data-aba=local]")
    p.wait_for_selector("#fonte-video:enabled")
    assert not p.locator(".fala").count() and p.is_disabled("#tocar") and not p.inner_text("#analise")
    p.click("#armazenamento summary")
    with p.expect_navigation():
        p.set_input_files("#restaurar-local",copia)
    p.click("[data-aba=local]")
    verificar()
    print("Cópia inválida rejeitada, limpeza e restauração OK", flush=True)
    # Os mesmos bytes WebM podem chegar em File sem tipo informado pelo dispositivo.
    p.set_input_files("#fonte-video", pasta/"original.webm")
    p.eval_on_selector("#fonte-video", """input => {
        const dados = new DataTransfer();
        dados.items.add(new File([input.files[0]], "original.webm"));
        input.files = dados.files;
        input.dispatchEvent(new Event("change", {bubbles:true}));
    }""")
    assert p.eval_on_selector("#fonte-video", "input => input.files[0].type") == ""
    p.wait_for_selector("#tocar:enabled")
    duracao = p.eval_on_selector("#original", "v => v.duration")
    p.fill("#titulo-video", "Sem MIME")
    salvo()
    p.click("#armazenamento summary")
    with p.expect_download() as arq:
        p.click("#backup-local")
    portatil = pasta/"sem-tipo.andre"
    arq.value.save_as(portatil)
    p.fill("#titulo-video", "Preservar")
    salvo()
    bruto = portatil.read_bytes()
    inicio = 4 + int.from_bytes(bruto[:4], "big")
    corrompida = pasta/"corrompida.andre"
    corrompida.write_bytes(bruto[:inicio] + bytes(len(bruto)-inicio))
    p.set_input_files("#restaurar-local", corrompida)
    expect(p.locator("#salvo-local")).to_contain_text("Falha")
    assert p.input_value("#titulo-video") == "Preservar"
    with p.expect_navigation():
        p.set_input_files("#restaurar-local", portatil)
    p.click("[data-aba=local]")
    p.wait_for_selector("#tocar:enabled")
    assert p.input_value("#titulo-video") == "Sem MIME"
    assert p.eval_on_selector("#original", "v => v.duration") == duracao
    assert "Bairro" in p.inner_text("#analise")
    print("WebM sem MIME restaurado, mídia corrompida recusada", flush=True)
    assert not envios
    p.click("[data-aba=criar]")
    p.fill("#form-peca [name=titulo]", "Cobertura")
    p.click("#form-peca button")
    p.locator("[data-painel=criar] [data-status=aprovada]").first.click()
    p.wait_for_selector("[data-painel=criar] [data-exportar]:enabled")
    envios.clear()
    p.click("[data-aba=oficina]")
    p.get_by_text("Preparar publicação manual", exact=True).click()
    form = p.locator("[data-preparo]")
    form.locator("button[type=submit]").click()
    expect(form.locator("output")).to_contain_text("Complete")
    for campo,valor in dict(legenda="Conheça a região",capa="capa.png",alt="Rua arborizada",
                            colaboradores="@exemplo",interno="2030-02-01T12:30").items():
        form.locator(f"[name={campo}]").fill(valor)
    form.locator("[name=privacidade]").select_option(label="Privado")
    form.locator("[name=revisado]").check()
    form.get_by_text("Tentar novamente", exact=True).or_(form.get_by_text("Validar preparação",exact=True)).first.dblclick()
    expect(form.locator("output")).to_contain_text("concluída")
    for largura in (360,390,430):
        p.set_viewport_size({"width":largura,"height":844})
        assert form.evaluate("""f=>Array.from(f.querySelectorAll('input,textarea,button,select')).every(
            e=>e.getBoundingClientRect().left>=0 && e.getBoundingClientRect().right<=innerWidth+1)""")
        if largura == 390 and os.getenv("CAPTURA_R5"):
            form.screenshot(path=os.environ["CAPTURA_R5"])
    p.reload()
    p.click("[data-aba=oficina]")
    p.get_by_text("Preparar publicação manual", exact=True).click()
    expect(form.locator("output")).to_contain_text("concluída")
    assert form.count() == 1 and form.locator("[name=interno]").input_value()=="2030-02-01T12:30"
    assert len(app.BANCO.get("estado",{})["pecas"]) == 1
    assert not envios and not erros, (envios, erros)
    print("Fila 360/390/430 • falha, retry, recarga e item único sem POST", flush=True)
    b.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        pasta = Path(tmp)
        servidor = iniciar(str(pasta/"isolado.db"))
        try:
            testar(pw,pasta,servidor.server_port)
        finally:
            parar(servidor)
