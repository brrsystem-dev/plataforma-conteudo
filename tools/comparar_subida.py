"""Compara a ordem de abertura da porta com a primeira conexão retida por 2 s."""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

R6 = "76c1c48ecfc42412df2bd6884e03bd0d501b82da"
ENSAIO = """
import app, psycopg, time
def reter(*args, **kwargs):
    print('conexao retida', flush=True)
    time.sleep(2)
    raise psycopg.OperationalError('simulacao')
psycopg.connect = reter
app.main()
"""


def medir(pasta, nome, esperado):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        porta = sock.getsockname()[1]
    env = dict(PATH=os.environ["PATH"], PORT=str(porta), AMBIENTE="teste",
               DATABASE_URL="postgresql://fixture@localhost/fixture",
               PLATAFORMA_SEGREDO="x"*40, EMAILS_AUTORIZADOS="teste@example.invalid")
    proc = subprocess.Popen([sys.executable, "-c", ENSAIO], cwd=pasta, env=env,
                            stdout=subprocess.PIPE, text=True)
    try:
        import selectors
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            assert sel.select(5)
        assert "conexao retida" in proc.stdout.readline() or "conexao retida" in proc.stdout.readline()
        tempo = time.monotonic()
        with socket.socket() as cliente:
            cliente.settimeout(1)
            aberta = cliente.connect_ex(("127.0.0.1", porta)) == 0
        print(nome, "porta durante espera:", aberta)
        assert aberta == esperado
        if not aberta:
            while time.monotonic() - tempo < 4:
                try:
                    with socket.create_connection(("127.0.0.1", porta), timeout=.2):
                        print(nome, "porta liberada após", round((time.monotonic()-tempo)*1000), "ms")
                        break
                except OSError:
                    time.sleep(.05)
            else:
                raise AssertionError("Porta não abriu")
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        archive = subprocess.check_output(["git", "archive", R6])
        subprocess.run(["tar", "-xf", "-", "-C", tmp], input=archive, check=True)
        medir(tmp, R6[:7], False)
        medir(Path.cwd(), "Candidata", True)
