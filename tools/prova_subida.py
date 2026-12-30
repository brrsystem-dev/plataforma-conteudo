"""Partida fria real com banco inicialmente desligado. Só usa socket privado."""
import http.client
import json
import os
import secrets
import selectors
import subprocess
import sys
import tempfile
import time


def verificar(porta, caminho, esperado):
    inicio = time.monotonic()
    cliente = http.client.HTTPConnection("127.0.0.1", porta, timeout=2)
    try:
        cliente.request("GET", caminho, headers={"Host": "ensaio.invalid"})
        resposta = cliente.getresponse()
        dados = json.loads(resposta.read())
        ms = round(1000 * (time.monotonic() - inicio))
        print(caminho, resposta.status, ms, "ms", dados.get("persistencia", "HTTP"))
        assert resposta.status == esperado and ms < 1500
        if caminho != "/livez" and esperado == 200:
            assert dados["producao"] and dados["persistencia"] == "postgres"
            print("schema", dados["schema_versao"])
    finally:
        cliente.close()


def main(tmp):
    env = dict(PATH=os.environ["PATH"], HOME=tmp, LANG="C.UTF-8")
    dados = tmp + "/pg"
    def pg(*cmd):
        subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL, check=True, timeout=30)
    pg("initdb", "-D", dados, "-U", "fixture", "-A", "trust", "-E", "UTF8", "--locale=C")
    env.update(PORT="0", AMBIENTE="producao", PUBLIC_HOST="ensaio.invalid",
               PLATAFORMA_SEGREDO=secrets.token_hex(32), GOOGLE_CLIENT_ID="teste",
               GOOGLE_CLIENT_SECRET="teste", EMAIL_ANDRE="teste@example.invalid",
               EMAILS_AUTORIZADOS="teste@example.invalid",
               GOOGLE_REDIRECT_URI="https://ensaio.invalid/auth/google/callback",
               DATABASE_URL=f"postgresql://fixture@localhost/postgres?host={tmp}")
    inicio = time.monotonic()
    proc = subprocess.Popen([sys.executable, "app.py"], env=env, stdout=subprocess.PIPE, text=True)
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            assert sel.select(5), "Timeout na abertura da porta"
        porta = int(proc.stdout.readline().split()[3].split(":")[-1])
        print("Porta aberta em", round(1000*(time.monotonic()-inicio)), "ms com PostgreSQL desligado")
        verificar(porta, "/livez", 200)
        verificar(porta, "/healthz", 503)
        ctl = ("pg_ctl", "-D", dados, "-w")
        pg(*ctl, "start", "-l", tmp+"/log", "-o", f"-k {tmp} -c listen_addresses=''")
        try:
            verificar(porta, "/healthz", 200)
            verificar(porta, "/readyz", 200)
            assert proc.poll() is None
            print("Mesmo processo, sem reinício da aplicação")
        finally:
            pg(*ctl, "stop")
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        main(tmp)
