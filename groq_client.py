"""Cliente Groq real (OpenAI-compatible), sem dependencias externas.
Le GROQ_API_KEY somente do ambiente. Nunca registra a chave.

Correcao 2026-12-27 (prova 1/7 e depois 0/7, json_validate_failed):
- modelo padrao openai/gpt-oss-20b (o 120b foi descontinuado na Groq);
- response_format json_schema com strict=True: a Groq forca a resposta
  no formato titulo/corpo/cena, em vez do json_object antigo, que so
  pede JSON e devolve 400 quando o modelo erra;
- reasoning_effort="low" e max_completion_tokens maior: o raciocinio
  do gpt-oss consome o mesmo limite de saida; com 700 tokens a
  resposta voltava vazia (failed_generation vazio);
- uma nova tentativa automatica se vier HTTP 400 de validacao;
- User-Agent de navegador (correcao do HTTP 403 error 1010).
"""
import json, os, urllib.request, urllib.error

MODEL = "openai/gpt-oss-20b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
TRANSPORT = None  # injetavel em testes (mock), sem rede e sem chave real

ESQUEMA_PECA = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "corpo": {"type": "string"},
        "cena": {"type": "string"},
    },
    "required": ["titulo", "corpo", "cena"],
    "additionalProperties": False,
}


def disponivel():
    return bool(os.getenv("GROQ_API_KEY")) or TRANSPORT is not None


def _payload(prompt, model):
    return {
        "model": model,
        "messages": [
            {"role": "system",
             "content": "Responda somente JSON valido em pt-BR, sem promessas financeiras."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
        "reasoning_effort": "low",
        "max_completion_tokens": 2500,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "peca_conteudo", "strict": True, "schema": ESQUEMA_PECA},
        },
    }


def _chamar(payload, timeout):
    if TRANSPORT is not None:
        return TRANSPORT(payload)
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY ausente")
    req = urllib.request.Request(
        ENDPOINT, data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/126.0 Safari/537.36"),
        },
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read(262144))
    except urllib.error.HTTPError as e:
        detalhe = ""
        try:
            corpo = json.loads(e.read(65536) or b"{}")
            erro = corpo.get("error") or {}
            detalhe = str(erro.get("code") or erro.get("type") or "")
            falhou = str(erro.get("failed_generation") or "")[:200]
            if falhou:
                detalhe = f"{detalhe} failed_generation={falhou!r}"
        except Exception:
            pass
        raise RuntimeError(f"Groq HTTP {e.code} {detalhe}".strip()) from None


def completar(prompt, *, model=None, timeout=45):
    model = model or os.getenv("GROQ_MODEL", MODEL)
    ultimo_erro = None
    for _tentativa in range(2):
        try:
            data = _chamar(_payload(prompt, model), timeout)
            break
        except RuntimeError as exc:
            ultimo_erro = exc
            if "HTTP 400" not in str(exc):
                raise
    else:
        raise ultimo_erro
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    return json.loads(content), {
        "modelo": data.get("model") or model,
        "tokens_in": int(usage.get("prompt_tokens") or 0),
        "tokens_out": int(usage.get("completion_tokens") or 0),
        "custo_usd": 0.0,
    }
