"""Apenas loopback, SQLite descartável e falhas controladas."""
import http.client
import json
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Thread
from unittest.mock import patch

import app


class Saude10(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.db = app.Banco("", caminho=pasta.name + "/teste.db", producao=False)
        self.real = self.db.saude
        config = patch.multiple(app, PRODUCAO=False, DATABASE_URL="", BANCO=self.db, _sonda=None)
        config.start()
        self.addCleanup(config.stop)
        self.http = app.ThreadingHTTPServer(("127.0.0.1", 0), app.App)
        Thread(target=self.http.serve_forever, kwargs={"poll_interval": .02}, daemon=True).start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.http.shutdown)

    def ler(self, rota="/healthz", esperado=200):
        c = http.client.HTTPConnection("127.0.0.1", self.http.server_port, timeout=3)
        try:
            c.request("GET", rota)
            r = c.getresponse()
            d = json.loads(r.read())
            self.assertEqual(r.status, esperado, d)
            self.assertEqual(d["ok"], esperado == 200)
            self.assertNotIn("privado", str(d))
            return d
        finally:
            c.close()

    def test_350ms_tres_ciclos(self):
        def lento():
            time.sleep(.35)
            return self.real()
        with patch.object(self.db, "saude", side_effect=lento) as fn:
            for _ in range(3):
                d = self.ler()
                self.assertGreaterEqual(d["sonda_ms"], 349)
                self.assertEqual(d["estado"], "lento")
            self.assertEqual(fn.call_count, 3)

    def test_consulta_bloqueada_e_consumo_da_amostra_recente(self):
        liberar = Event()

        def travada():
            liberar.wait(4)
            return self.real()
        with patch.object(self.db, "saude", side_effect=travada) as fn, patch.object(app, "HEALTH_WAIT_S", .08):
            try:
                with ThreadPoolExecutor(5) as pool:
                    dados = list(pool.map(lambda _: self.ler("/readyz", 503), range(5)))
                self.assertEqual({d["estado"] for d in dados}, {"aguardando"})
                self.ler("/livez")
                app.iniciar_sonda()
                self.assertEqual(fn.call_count, 1)
            finally:
                liberar.set()
                app._sonda.result(2)
            self.assertTrue(self.ler()["recuperado"])
            self.assertEqual(fn.call_count, 1)

    def test_expiracao_falha_e_recuperacao(self):
        app.iniciar_sonda().result(2)
        with patch.object(self.db, "_conn", side_effect=app.BancoIndisponivel("privado")):
            with patch.object(app, "HEALTH_MAX_AGE_S", 0):
                self.ler("/readyz", 503)
            self.assertEqual(self.ler("/healthz", 503)["estado"], "conexao")
            self.ler("/livez")
        self.assertTrue(self.ler("/readyz")["recuperado"])
        self.assertFalse(self.ler()["recuperado"])

    def test_schema_invalido_e_excecao(self):
        with self.db._conn() as c:
            c.execute("DELETE FROM schema_migrations")
        self.assertEqual(self.ler("/readyz", 503)["estado"], "schema")
        with patch.object(self.db, "saude", side_effect=OSError("privado")):
            self.assertEqual(self.ler("/healthz", 503)["estado"], "erro")

    def test_periodica_e_amostra_vencida(self):
        parar = Event()
        terminou = Event()

        def sinalizar():
            resultado = self.real()
            terminou.set()
            return resultado

        with patch.object(app, "HEALTH_PERIOD_S", .02), patch.object(self.db, "saude", side_effect=sinalizar):
            worker = Thread(target=app._periodica, args=(parar,), daemon=True)
            worker.start()
            try:
                self.assertTrue(terminou.wait(2))
            finally:
                parar.set()
                worker.join(1)
            app._sonda.result(1)
            app._sonda.inicio -= app.HEALTH_MAX_AGE_S + 1
        with patch.object(self.db, "saude", side_effect=OSError("privado")) as fn:
            self.ler("/readyz", 503)
            fn.assert_called_once()

    def test_resolucao_presa_expira_e_recupera(self):
        desbloquear = Event()
        iniciou = Event()

        def resolver():
            iniciou.set()
            desbloquear.wait(3)
            raise OSError("privado")

        with patch.object(self.db, "_conn", side_effect=resolver) as conectar:
            sonda = app.iniciar_sonda()
            try:
                self.assertTrue(iniciou.wait(1))
                sonda.inicio -= app.HEALTH_MAX_AGE_S + 1
                with patch.object(app, "HEALTH_WAIT_S", .01):
                    self.assertEqual(self.ler("/readyz", 503)["estado"], "expirado")
                self.ler("/livez")
                conectar.assert_called_once()
            finally:
                desbloquear.set()
                sonda.result(1)
        self.assertTrue(self.ler()["recuperado"])

    def test_erro_sql_sem_detalhes(self):
        with patch.object(self.db, "_conn") as conexao:
            conexao.return_value.__enter__.return_value.execute.side_effect = TimeoutError("privado")
            self.assertEqual(self.ler("/healthz", 503)["estado"], "consulta")
        self.assertTrue(self.ler()["recuperado"])
