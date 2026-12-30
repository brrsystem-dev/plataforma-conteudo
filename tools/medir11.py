"""Executar na raiz de cada revisão com PYTHONPATH=tools e ambiente de teste."""
import collections, http.client, json, resource, shutil, statistics, tempfile, time
from pathlib import Path
from threading import Event, Thread
from auditoria_rodada3 import app, iniciar, parar, sync_playwright
from calibrar_af8 import casos
import base64

def medir():
    rel = {"linhas": len(Path("app.py").read_text().splitlines()), "bytes": Path("app.py").stat().st_size}
    app.EMAIL_ANDRE = app.EMAILS_AUTORIZADOS
    t = time.perf_counter()
    server = iniciar(str(Path(tmp)/"teste.db"))
    rel["inicio_servidor_ms"] = round(1000*(time.perf_counter()-t),2)
    banco = app.BANCO
    conn = banco._conn
    sql = collections.Counter()
    def conexao():
        c = conn()
        c.set_trace_callback(lambda q: sql.update([q.split()[0]]))
        return c
    banco._conn = conexao
    token = app.criar_sessao(app.EMAIL_ANDRE)
    def req(path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=20)
        c.request("GET" if body is None else "POST", "/api/"+path,
                  None if body is None else json.dumps(body),
                  {"Content-Type":"application/json","Cookie":"sessao="+token,"X-CSRF":app.csrf_da_sessao(token)})
        r = c.getresponse()
        data = r.read()
        c.close()
        assert r.status in (200,201), (r.status,path)
        return data
    def medir_api(path, body=None, n=25):
        sql.clear()
        tempos = []
        for i in range(n):
            t = time.perf_counter()
            data = req(path, body(i) if body else None)
            tempos.append(round((time.perf_counter()-t)*1000,2))
        rel[path] = dict(n=n,media=round(statistics.mean(tempos),2),mediana=statistics.median(tempos),
                         bytes_final=len(data),sql=dict(sql),ms=tempos)
        if n>=20:
            rel[path]["p95"] = sorted(tempos)[int(.95*n)]
        return json.loads(data)
    try:
        base = medir_api("state")
        rel["base_bytes"] = {k:len(json.dumps(v,ensure_ascii=False).encode()) for k,v in base["base"].items()}
        novo = Path("backend/projects.py").exists()
        if novo:
            medir_api("v1/dashboard")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            url = f"http://127.0.0.1:{server.server_port}"
            page = browser.new_page()
            page.context.add_cookies([dict(url=url,name="sessao",value=token)])
            page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url+"/") else r.abort())
            calls = []
            page.on("request", lambda r:calls.append(r.url.split("/")[-1]))
            t=time.perf_counter()
            page.goto(url)
            page.wait_for_selector('[data-painel=hoje] h2', timeout=6000)
            rel["inicio_painel_ms"]=round((time.perf_counter()-t)*1000,2)
            rel["requests"]=len(calls)
            browser.close()
        crm = "v1/crm/conversations" if novo else "conversas"
        contato=lambda i: dict(nome="Fixture",palavra_chave="GUIA",chave_idempotencia=f"op-{i}")
        medir_api(crm,contato)
        p=req("pecas",{"titulo":"Bairro"})
        idp=json.loads(p)["estado"]["pecas"][0]["id"]
        medir_api("pecas/atualizar",lambda i:dict(id=idp,campos={"titulo":f"Tema {i}"}))
        _,_,d,img=next(iter(casos()))
        e=banco.get("estado",{})
        meta,_=app.sincronizar_ativo(banco,e,dict(arquivo="teste.webp",imagem_base64=base64.b64encode(img).decode(),direitos_confirmados=True))
        banco.set("estado",e)
        d["foto"]=meta["id"]
        previa=medir_api("af/preview",lambda i:dict(capa=d),3)
        capa=json.loads(req("af/salvar",dict(capa=d,token=previa["token"])))["estado"]["pecas"][-1]
        req("pecas/status",dict(id=capa["id"],status="aprovada"))
        medir_api("pecas/exportar",lambda i:dict(id=capa["id"]),3)
        evento=Event()
        original=app.af.render
        def lenta(*a,**kw):
            evento.set()
            time.sleep(.4)
            return original(*a,**kw)
        app.af.render=lenta
        th=Thread(target=req,args=("af/preview",dict(capa=d)))
        th.start()
        assert evento.wait(5)
        t=time.perf_counter()
        req(crm,contato(99))
        rel["crm_durante_render_ms"]=round((time.perf_counter()-t)*1000,2)
        th.join()
        if novo:
            medir_api("v1/projects",lambda i:dict(title=f"Teste {i}",document={"pages":[]},project_type="storyboard"))
        rel["rss_max_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rel["cpu_s"]=time.process_time()
        print(json.dumps(rel,indent=2))
    finally:
        parar(server)

with tempfile.TemporaryDirectory() as tmp:
    medir()
