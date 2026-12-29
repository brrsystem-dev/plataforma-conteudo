"""Servidor MCP stdio local. Somente transformações de texto sem estado."""
import json
import sys

import oficina
import carrossel

FERRAMENTAS = [
    {"name": "planejar", "description": "Preparar três rascunhos sem salvar ou aprovar.",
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


def responder(msg):
    base = {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None}

    def erro(codigo, texto):
        return dict(base, error={"code": codigo, "message": texto})

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return erro(-32600, "Mensagem inválida")
    if "id" not in msg:
        return None
    metodo = msg["method"]
    params = msg.get("params", {})
    if not isinstance(params, dict):
        return erro(-32602, "Parâmetros inválidos")
    if metodo == "initialize":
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
            if nome == "modelos" and args == {}:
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
    for linha in sys.stdin:
        try:
            resposta = responder(json.loads(linha))
        except (ValueError, RecursionError):
            resposta = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON inválido"}}
        if resposta is not None:
            print(json.dumps(resposta), flush=True)
