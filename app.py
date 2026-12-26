"""Servidor autenticado. Modo local (loopback) por padrao; modo publico
quando PUBLIC_HOST estiver definido, para hospedagem gratuita com HTTPS.
Nada publica, nada envia.
Modo dev: sem PLATAFORMA_SENHA, o acesso é aberto (sem login). Com
PLATAFORMA_SENHA definida, a sessão é por cookie HttpOnly assinado.
Aprovação exclusiva do André (usuário único). Em modo dev sem senha,
aprovar e exportar são travados no servidor: só gerar e revisar.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import engine
import studio

ROOT = Path(__file__).parent / "static"
PORT = int(os.getenv("PORT", "8050"))
SENHA = os.getenv("PLATAFORMA_SENHA", "")
SEGREDO = os.getenv("PLATAFORMA_SEGREDO", secrets.token_hex(32))
PUBLIC_HOST = os.getenv("PUBLIC_HOST", "")
PUBLIC = bool(PUBLIC_HOST)
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def _token():
    return hmac.new(SEGREDO.encode(), b"andre", hashlib.sha256).hexdigest()


class App(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, data, status=200, mime="application/json", extra=None):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' blob: data:; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'self'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)
        print(f"{self.command} {self.path} -> {status}", flush=True)

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if PUBLIC:
            return host == PUBLIC_HOST
        return self.headers.get("Host") in {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}

    def _auth(self):
        if not SENHA:
            return True
        cookie = self.headers.get("Cookie", "")
        m = re.search(r"sessao=([0-9a-f]+)", cookie)
        return bool(m) and hmac.compare_digest(m.group(1), _token())

    def do_GET(self):
        if not self._host_ok():
            return self.reply({}, 403)
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.reply((ROOT / name).read_bytes(), 200, mime)
        if not self._auth():
            return self.reply({"error": "Faça login."}, 401)
        if self.path == "/state":
            st = engine.state()
            st["dev"] = not SENHA
            return self.reply(st)
        rota_arte = re.fullmatch(r"/arte/([\w-]+)", urlparse(self.path).path)
        if rota_arte:
            formato = parse_qs(urlparse(self.path).query).get("formato", [""])[0]
            if formato not in ("1080x1350", "1080x1920"):
                return self.reply({"error": "Formato inválido."}, 400)
            st = engine.state()
            piece = next((p for p in st["pieces"] if p["id"] == rota_arte.group(1)), None)
            if not piece:
                return self.reply({}, 404)
            tem_marca = st["marca"]["tem_logo"] and st["marca"]["tem_foto"]
            try:
                png = studio.render(piece, formato, tem_marca)
            except Exception as exc:
                return self.reply({"error": f"Falha ao renderizar a arte: {exc}"}, 500)
            return self.reply(png, 200, "image/png")
        return self.reply({}, 404)

    def do_POST(self):
        host = self.headers.get("Host")
        origin_ok = self.headers.get("Origin") in {"http://" + host, "https://" + host}
        if not self._host_ok() or not origin_ok \
                or self.headers.get("Content-Type") != "application/json":
            return self.reply({}, 403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n < 2_000_000:
                raise ValueError()
            d = json.loads(self.rfile.read(n))
            if self.path == "/login":
                if SENHA and not hmac.compare_digest(str(d.get("senha", "")), SENHA):
                    return self.reply({"error": "Senha incorreta."}, 401)
                cookie = f"sessao={_token()}; HttpOnly; SameSite=Strict; Path=/"
                if PUBLIC:
                    cookie += "; Secure"
                return self.reply({"ok": True}, extra={"Set-Cookie": cookie})
            if not self._auth():
                return self.reply({"error": "Faça login."}, 401)
            if self.path in ("/approve", "/export") and not SENHA:
                return self.reply({"error": "Aprovação e exportação travadas no modo dev sem senha."}, 403)
            rotas = {
                "/generate": lambda: {"id": engine.generate(
                    d["key"], int(d.get("count", 7)), int(d.get("semana_offset", 0)))},
                "/edit": lambda: engine.edit_piece(d["piece"], d.get("campos", {})),
                "/regen": lambda: engine.regenerate_field(d["piece"], d["campo"]),
                "/approve": lambda: engine.approve(d["piece"], "andre"),
                "/export": lambda: engine.export_package(d["piece"]),
                "/advance": lambda: {"id": engine.advance(
                    d["piece"], d.get("contact", ""), d.get("origem", "manual"))},
                "/brand": lambda: {k: v for k, v in engine.set_brand(
                    d.get("logo", ""), d.get("foto", ""), d.get("telefone"),
                    d.get("bairro"), d.get("publico")).items()
                    if k not in ("logo", "foto")},
            }
            if self.path not in rotas:
                return self.reply({}, 404)
            return self.reply(rotas[self.path]())
        except PermissionError as exc:
            return self.reply({"error": str(exc)}, 403)
        except (ValueError, TypeError, KeyError) as exc:
            return self.reply({"error": str(exc) or "Confira a solicitação."}, 400)
        except Exception:
            return self.reply({"error": "Operação interrompida. Confira o histórico."}, 500)


if __name__ == "__main__":
    bind = "0.0.0.0" if PUBLIC else "127.0.0.1"
    print(f"Servidor em {bind}:{PORT} (publico={PUBLIC})", flush=True)
    ThreadingHTTPServer((bind, PORT), App).serve_forever()
