"""MCP stdio sem acesso ao banco. Escrita exclusiva em pasta nova após elicitação."""
import json
import os
import secrets
import sys
import tempfile

import oficina
import carrossel

FERRAMENTAS = [
    {"name": "planejar", "description": "Preparar 1 rascunho por padrão ou 3 com quantidade='3', sem salvar ou aprovar.",
     "inputSchema": {"type": "object", "additionalProperties": False,
                     "properties": {k: {"type": "string", "maxLength": v}
                                    for k, v in oficina.LIMITES.items()},
                     "required": ["tema", "publico", "tom", "modelo"]}},
    {"name": "revisar", "description": "Revisar uma bio pública.",
     "inputSchema": {"type": "object", "properties": {"bio": {"type": "string", "maxLength": 320}},
                     "required": ["bio"], "additionalProperties": False}},
]
FERRAMENTAS[0]["inputSchema"]["properties"]["tom"]["enum"] = ["direto", "acolhedor"]
FERRAMENTAS[0]["inputSchema"]["properties"]["modelo"]["enum"] = ["guia", "pergunta", *carrossel.MODELOS]


FERRAMENTAS.append({"name": "modelos", "description": "Consultar modelos e ajustes locais.",
                    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}})


def ferramenta(nome, descricao, campos):
    return dict(name=nome, description=descricao, inputSchema={
        "type": "object", "properties": {k: {"type": "string", "minLength": 1, "maxLength": n}
                                       for k, n in campos.items()},
        "required": list(campos), "additionalProperties": False})


FERRAMENTAS.extend([
    ferramenta("analisar_referencia", "Analisa texto fornecido sem buscar URLs.", {"texto": 2000}),
    ferramenta("listar_rascunhos", "Lista somente IDs criados nesta sessão.", {}),
    ferramenta("ler_rascunho", "Lê da memória um rascunho confirmado nesta sessão.", {"id": 16}),
    ferramenta("salvar_rascunho", "Solicita confirmação humana para criar JSON local. Até 20 por sessão. "
               "Somente texto editorial sem dados privados. Nenhum acesso ao banco ou publicação.",
               {"titulo": 120, "texto": 2000}),
])


def resultado(chave, dados):
    return {"jsonrpc": "2.0", "id": chave, "result": {
        "content": [{"type": "text", "text": json.dumps(dados, ensure_ascii=False)}]}}


class Sessao:
    def __init__(self):
        self.rascunhos = {}
        self.pendente = None
        self.elicitar = False
        self.pasta = None

    def solicitar(self, chave, args):
        if (not self.elicitar or self.pendente or len(self.rascunhos) >= 20 or
                not isinstance(args, dict) or set(args) != {"titulo", "texto"}):
            raise ValueError
        for k, limite in (("titulo", 120), ("texto", 2000)):
            v = args[k]
            if not isinstance(v, str) or not v.strip() or len(v) > limite or not v.replace("\n", "").isprintable():
                raise ValueError
        pedido = "confirmar-" + secrets.token_hex(12)
        self.pendente = (pedido, chave, dict(args))
        return {"jsonrpc": "2.0", "id": pedido, "method": "elicitation/create", "params": {
            "message": "Gravar este rascunho em JSON local privado? Recuse se contiver dados sensíveis.\n" +
                       json.dumps(args, ensure_ascii=False),
            "requestedSchema": {"type": "object", "properties": {
                "confirmar": {"type": "boolean", "title": "Autorizo gravar este rascunho local"}},
                "required": ["confirmar"]}}}

    def concluir(self, msg):
        _, chave, args = self.pendente
        self.pendente = None
        r = msg.get("result")
        if ("error" in msg or not isinstance(r, dict) or r.get("action") != "accept" or
                not isinstance(r.get("content"), dict) or r["content"].get("confirmar") is not True):
            return resultado(chave, {"gravado": False})
        rid = secrets.token_hex(8)
        item = dict(args, id=rid, status="rascunho")
        try:
            if self.pasta is None:
                self.pasta = tempfile.mkdtemp(prefix="rascunhos-mcp-", dir=".")
            destino = os.path.join(self.pasta, rid + ".json")
            with os.fdopen(os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf8") as f:
                json.dump(item, f, ensure_ascii=False)
        except OSError:
            return resultado(chave, {"gravado": False, "erro": "Falha de armazenamento local."})
        self.rascunhos[rid] = item
        return resultado(chave, {"gravado": True, "id": rid,
                                 "arquivo": os.path.join(os.path.basename(self.pasta), rid + ".json")})


def responder(msg, sessao=None):
    sessao = sessao or Sessao()
    if (isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and "method" not in msg
            and sessao.pendente and msg.get("id") == sessao.pendente[0]):
        return sessao.concluir(msg)
    base = {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None}

    def erro(codigo, texto):
        return dict(base, error={"code": codigo, "message": texto})

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return erro(-32600, "Mensagem inválida")
    if "id" not in msg:
        if (msg["method"] == "notifications/cancelled" and sessao.pendente and
                isinstance(msg.get("params"), dict) and msg["params"].get("requestId") == sessao.pendente[1]):
            sessao.pendente = None
        return None
    metodo = msg["method"]
    params = msg.get("params", {})
    if not isinstance(params, dict):
        return erro(-32602, "Parâmetros inválidos")
    if metodo == "initialize":
        caps = params.get("capabilities")
        sessao.elicitar = isinstance(caps, dict) and isinstance(caps.get("elicitation"), dict)
        sessao.pendente = None
        resultado = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                     "serverInfo": {"name": "oficina", "version": "1.0.0"}}
    elif metodo == "ping":
        resultado = {}
    elif metodo == "tools/list":
        resultado = {"tools": FERRAMENTAS}
    elif metodo == "tools/call":
        args = params.get("arguments", {})
        nome = params.get("name")
        try:
            if nome == "salvar_rascunho":
                if not sessao.elicitar:
                    return erro(-32602, "Cliente sem confirmação humana MCP. Escrita bloqueada.")
                return sessao.solicitar(msg["id"], args)
            if nome == "analisar_referencia" and isinstance(args, dict) and set(args) == {"texto"}:
                dados = oficina.analisar(args["texto"])
            elif nome == "listar_rascunhos" and args == {}:
                dados = list(sessao.rascunhos)
            elif (nome == "ler_rascunho" and isinstance(args, dict) and set(args) == {"id"}
                  and isinstance(args["id"], str) and args["id"] in sessao.rascunhos):
                dados = sessao.rascunhos[args["id"]]
            elif nome == "modelos" and args == {}:
                dados = dict(modelos=carrossel.MODELOS, ajustes=carrossel.OPCOES)
            elif nome == "planejar":
                dados = oficina.planejar(oficina.memoria(args))
            elif (nome == "revisar" and isinstance(args, dict) and set(args) == {"bio"}
                  and isinstance(args["bio"], str) and len(args["bio"]) <= 320):
                dados = oficina.revisar(args["bio"])
            else:
                raise ValueError
        except ValueError:
            return erro(-32602, "Ferramenta ou argumentos inválidos")
        resultado = {"content": [{"type": "text", "text": json.dumps(dados, ensure_ascii=False)}]}
    else:
        return erro(-32601, "Método desconhecido")
    return dict(base, result=resultado)


if __name__ == "__main__":
    sessao = Sessao()
    for linha in sys.stdin:
        try:
            resposta = responder(json.loads(linha), sessao)
        except (ValueError, RecursionError):
            resposta = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON inválido"}}
        if resposta is not None:
            print(json.dumps(resposta), flush=True)
