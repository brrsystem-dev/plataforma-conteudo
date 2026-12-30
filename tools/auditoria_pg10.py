"""Teste opcional. PostgreSQL local em socket privado, sem porta TCP ou URL externa."""
import os
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import app


def validar(url):
    bancos = [app.Banco(url, producao=False) for _ in range(4)]
    db = bancos[0]
    assert db.saude()["ok"]
    inicio = threading.Barrier(len(bancos))

    def gravar(par):
        i, banco = par
        inicio.wait(timeout=5)
        with banco.transacao():
            estado = banco.get("estado", {})
            estado.setdefault("projetos", []).append(i)
            banco.set("estado", estado)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(gravar, enumerate(bancos)))
    assert sorted(db.get("estado", {})["projetos"]) == list(range(4))
    print("Quatro conexões simultâneas, quatro inclusões preservadas")
    backup = app.exportar_backup(db)
    try:
        with db.transacao():
            db.salvar_ativo("teste", {"id": "teste"}, b"fixture")
            db.set("estado", {})
            raise InterruptedError
    except InterruptedError:
        pass
    assert db.obter_ativo("teste") is None
    assert app.exportar_backup(db)["checksum_sha256"] == backup["checksum_sha256"]
    db.set("estado", {"projetos": []})
    app.restaurar_backup(db, backup)
    assert app.exportar_backup(db)["checksum_sha256"] == backup["checksum_sha256"]
    print("Rollback de ativo e estado e restauração v2 com checksum OK")
    return db


def main():
    # O diretório privado impede acesso de outros usuários ao socket.
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        pasta = str(Path(tmp) / "dados")
        ambiente = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
        def executar(*args):
            subprocess.run(args, env=ambiente, check=True, stdout=subprocess.DEVNULL)

        executar("initdb", "-D", pasta, "-U", "fixture", "-A", "trust", "-E", "UTF8", "--locale=C")
        ctl = ("pg_ctl", "-D", pasta, "-w")
        executar(*ctl, "start", "-l", tmp + "/log", "-o", f"-k {tmp} -c listen_addresses=''")
        try:
            db = validar(f"postgresql://fixture@localhost/postgres?host={tmp}")
        finally:
            executar(*ctl, "stop")
        assert not db.saude()["ok"]
        executar(*ctl, "start", "-l", tmp + "/log", "-o", f"-k {tmp} -c listen_addresses=''")
        try:
            assert db.saude()["ok"] and len(db.get("estado", {})["projetos"]) == 4
            print("Parada detectada e recuperação após reinício com quatro projetos OK")
        finally:
            executar(*ctl, "stop")


if __name__ == "__main__":
    main()
