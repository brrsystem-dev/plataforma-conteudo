"""Executar da raiz com python tools/auditoria_uso.py. Apenas SQLite temporário."""
import base64
import shutil
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from auditoria_rodada3 import app, arquivo, iniciar, parar


def auditar(browser, url):
    estado = app.estado_padrao()
    nomes = [x["arquivo"] for x in app.carregar_base()["galeria"]] + ["avatar-teste.png"]
    assert len(set(nomes)) == 95

    def inserir(i):
        imagem = arquivo(nomes[i], (i * 2, 50, 180))
        app.sincronizar_ativo(app.BANCO, estado, dict(
            arquivo=imagem["name"], imagem_base64=base64.b64encode(imagem["buffer"]).decode()))

    for i in range(45):
        inserir(i)
    app.BANCO.set("estado", estado)
    p = browser.new_page(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 844})
    p.set_default_timeout(10000)
    p.context.add_cookies([dict(url=url, name="sessao", value=app.criar_sessao(app.EMAILS_AUTORIZADOS))])
    erros, respostas = [], []
    p.on("pageerror", lambda e: erros.append(type(e).__name__))
    p.on("requestfailed", lambda r: erros.append(r.failure))
    p.on("response", lambda r: erros.append(r.status) if r.status >= 400 else respostas.append(r.url))
    p.goto(url)
    p.click("[data-aba=imagens]")
    imagens = p.locator("#sincronizadas img")
    for n in (24, 21):
        if n == 21:
            p.click("#sync-prox")
        assert imagens.count() == n
        for img in imagens.all():
            img.scroll_into_view_if_needed()
            p.wait_for_function("img => img.naturalWidth > 0", arg=img.element_handle())
    assert len({r for r in respostas if r.endswith("miniatura.webp")}) == 45 and not erros, erros
    print("45 WebP distintas decodificadas, zero erros HTTP/rede/JS", flush=True)
    painel = p.locator("[data-painel=imagens]")
    assert "45/95" in painel.inner_text() and "até 95" in painel.inner_text()
    assert painel.locator("progress").first.evaluate("e=>e.max===95 && e.value===45")
    p.set_input_files("[name=arquivos]", [arquivo(f"{n}.png", "red") for n in range(95)])
    assert "95 arquivo" in painel.inner_text()
    p.click("[data-aba=marca]")
    dados = dict(identidade="Consultoria local", assinatura="Visite com calma", publico="Famílias com filhos",
                 pilares="Mobilidade", proibicoes="lucro certo", bons="Como decidir?", maus="Compre já")
    for k, v in dados.items():
        p.fill(f"#form-marca [name={k}]", v)
    p.fill("#form-marca [data-marca-kit=fundo]", "#213546")
    p.click("#form-marca button")
    p.wait_for_selector("#marca-status:not(:empty)")
    p.reload()
    p.click("[data-aba=oficina]")
    for qtd, tema, total in [(1, "Bairro", 1), (3, "Trajeto", 4)]:
        assert p.input_value("#plano [name=quantidade]") == "1"
        p.fill("#plano [name=tema]", tema)
        assert p.input_value("#plano [name=publico]") == dados["publico"]
        publico = "Casais" if qtd == 3 else dados["publico"]
        p.fill("#plano [name=publico]", publico)
        if qtd == 3:
            p.select_option("#plano [name=quantidade]", "3")
        p.click("#plano button.primario")
        p.wait_for_selector("#retorno:not(:empty)")
        pecas = app.BANCO.get("estado", {})["pecas"]
        assert len(pecas) == total, p.inner_text("#retorno")
        assert all(publico in x["direcao"] and x["briefing"]["publico"] == publico
                   and x["estrategia"]["pilar"] == "Mobilidade" and "Vamos conferir?" in x["roteiro"]
                   and x["arte"]["kit"]["fundo"] == "#213546" for x in pecas[-qtd:])
    p.click("[data-aba=conversas]")
    p.click("[data-painel=conversas] details summary")
    with p.expect_response("**/api/conversas/teste"):
        p.click("[data-conversa-teste]")
    p.wait_for_selector("[data-conversa-teste]:enabled", state="attached")
    assert "Fluxo CRM" not in p.inner_text("#lista-conversas")
    p.select_option("#c-teste", "1")
    p.wait_for_selector("#lista-conversas :text('Fluxo CRM')")
    p.reload()
    p.click("[data-aba=conversas]")
    assert "Fluxo CRM" not in p.inner_text("#lista-conversas")
    assert p.input_value("#plano [name=publico]") == "Casais"
    for k, v in dados.items():
        assert p.input_value(f"#form-marca [name={k}]") == v
    print("Marca, Público, 1 + 3 e isolamento CRM OK", flush=True)
    for largura in (360, 390, 430):
        p.set_viewport_size({"width": largura, "height": 844})
        for aba in ("imagens", "marca", "oficina", "conversas", "local"):
            p.click(f"[data-aba={aba}]")
            p.wait_for_timeout(350)
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (aba, largura)
            assert p.locator(f"[data-painel={aba}]").evaluate("""el => [...el.querySelectorAll(
                'button,input,select,textarea,progress,canvas')].every(x => !x.offsetWidth ||
                (x.getBoundingClientRect().left >= -1 && x.getBoundingClientRect().right <= innerWidth+1))"""), (aba, largura)
        print(largura, "px • cinco painéis OK", flush=True)
    assert not erros, erros
    estado = app.BANCO.get("estado", {})
    for i in range(45, 95):
        inserir(i)
    app.BANCO.set("estado", estado)
    p.reload()
    p.click("[data-aba=imagens]")
    assert "94/94 catalogadas + 1 avatar/extra = 95/95 vagas" in painel.inner_text()
    assert painel.locator("progress").first.evaluate("e=>e.max===95 && e.value===95")
    p.wait_for_load_state("networkidle")
    assert not erros, erros
    print("94 catalogadas + avatar, contador e barra 95/95 OK", flush=True)
    # Falha induzida em fase separada da medição normal.
    p.reload()
    p.route("**/miniatura.webp", lambda rota: rota.abort(), times=1)
    p.click("[data-aba=imagens]")
    p.wait_for_function("""() => [...document.querySelectorAll('#sincronizadas img')]
        .some(x=>x.naturalWidth)""")
    p.wait_for_timeout(1200)
    assert len(erros) == 1 and any("retry=1" in url for url in respostas), erros
    print("Recuperação após interrupção simulada OK")


if __name__ == "__main__":
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        servidor = iniciar(str(Path(tmp)/"uso.db"))
        try:
            auditar(pw.chromium.launch(executable_path=shutil.which("chromium")),
                    f"http://127.0.0.1:{servidor.server_port}")
        finally:
            parar(servidor)
