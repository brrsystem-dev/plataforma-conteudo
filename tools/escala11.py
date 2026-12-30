"""PYTHONPATH=.:tools:tests python tools/escala11.py. Dados sintéticos locais."""
import json
import statistics
import tempfile
import time
from pathlib import Path
import app
from backend import projects
from test_projects11 import check_concurrency, design
import auditoria_pg10


def medir(db):
    def executar(dados=None):
        return projects.handle(db,"escala","/api/v1/projects",{},dados,False,None)
    ultimo=0
    for n in (10,100,500,1000):
        start=time.perf_counter()
        for i in range(ultimo,n):
            executar(dict(title=f"Teste {i}",document=design()))
        tempo=time.perf_counter()-start
        amostra=[]
        for _ in range(30):
            start=time.perf_counter()
            r=executar()
            amostra.append((time.perf_counter()-start)*1000)
            assert r["total"]==n and len(r["items"])==min(25,n)
        print(json.dumps(dict(banco=db.tipo,projetos=n,criacao_media_ms=round(1000*tempo/(n-ultimo),2),
              leituras=len(amostra),mediana_ms=round(statistics.median(amostra),2),
              p95_ms=round(sorted(amostra)[28],2),bytes=len(json.dumps(r).encode()))))
        ultimo=n


def validar(url):
    db=app.Banco(url,producao=False)
    check_concurrency(db)
    print("PostgreSQL, quatro edições de v1, uma v2 e três 409")
    medir(db)
    db.set("estado",{"projetos":[1,2,3,4]})
    backup=app.exportar_backup(db)
    assert len(backup["estado"]["studio_v1"]["projects"])==1001
    with tempfile.TemporaryDirectory() as tmp:
        dest=app.Banco("",str(Path(tmp)/"copy.db"),False)
        checksum=backup["checksum_sha256"]
        app.restaurar_backup(dest,backup)
        assert app.exportar_backup(dest)["checksum_sha256"]==checksum
        print("PostgreSQL → SQLite, cópia de 1001 projetos e histórico, checksum OK")
    return db


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        medir(app.Banco("",str(Path(tmp)/"teste.db"),False))
    auditoria_pg10.validar=validar
    auditoria_pg10.main()
