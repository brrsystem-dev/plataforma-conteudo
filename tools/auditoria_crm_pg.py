"""Teste de reserva CRM em banco descartável, sem socket TCP, usando a fixture da R10."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
import auditoria_pg10
import app
from backend import crm_repo


def ensaio(url):
    db = auditoria_original(url)
    outros = [app.Banco(url,producao=False) for _ in range(4)]
    inicio = Barrier(len(outros))
    autor = "fixture@example.invalid"

    def disputar(banco):
        item = app.criar_conversa({"nome":"Fixture", "chave_idempotencia":"r18-pg"},autor)
        inicio.wait(timeout=10)
        # Quatro conexões PostgreSQL sem o lock da classe HTTP.
        with banco._sessao() as c:
            with patch.object(banco._local,"conexao",c,create=True):
                if not crm_repo.reservar(banco,item,0):
                    return False
                estado = banco.get("estado",{})
                estado["conversas"] = [item]
                banco.set("estado", estado)
                return True

    with ThreadPoolExecutor(4) as pool:
        ganhos = list(pool.map(disputar,outros))
    assert sum(ganhos) == 1
    assert crm_repo.pagina(db,{})["total"] == 1
    assert crm_repo.procurar(db,autor,False,"r18-pg") == db.get("estado",{})["conversas"][0]
    print("Quatro reservas concorrentes sem lock global, uma persistida e três recusadas pelo índice SQL")
    return db


if __name__ == "__main__":
    auditoria_original = auditoria_pg10.validar
    with patch.object(auditoria_pg10,"validar",ensaio):
        auditoria_pg10.main()
