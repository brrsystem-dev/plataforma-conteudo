"""Cliente Groq real (OpenAI-compatible), sem dependências externas.
Lê GROQ_API_KEY somente do ambiente. Nunca registra a chave."""
import json, os, urllib.request, urllib.error
MODEL = "openai/gpt-oss-20b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
# Injetável em testes (mock), sem rede e sem chave real.
TRANSPORT = None

def disponivel():
    return bool(os.getenv("GROQ_API_KEY")) or TRANSPORT is not None

def completar(prompt, *, model=None, timeout=45):
    model = model or os.getenv("GROQ_MODEL", MODEL)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Responda somente JSON válido em pt-BR, sem promessas financeiras."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 700,
        "response_format": {"type": "json_object"},
    }
    if TRANSPORT is not None:
        data = TRANSPORT(payload)
    else:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY ausente")
        req = urllib.request.Request(
            ENDPOINT, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                     "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
                     "Accept": "application/json"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read(262144))
        except urllib.error.HTTPError as e:
            try:
                body = e.read(500).decode("utf-8", "replace")
            except Exception:
                body = ""
            raise RuntimeError(f"Groq HTTP {e.code}: {body}") from None
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    return json.loads(content), {
        "modelo": data.get("model") or model,
        "tokens_in": int(usage.get("prompt_tokens") or 0),
        "tokens_out": int(usage.get("completion_tokens") or 0),
        "custo_usd": 0.0,  # plano gratuito/limites; sem cobrança presumida
    }
