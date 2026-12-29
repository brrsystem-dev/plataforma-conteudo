"""Sincroniza UM ativo autorizado para o armazenamento privado da plataforma.

Gera miniatura WebP de até 480px e grava miniatura + metadados no Postgres
(DATABASE_URL do ambiente seguro). O original continua fora do repositório
público e não é persistido no banco. Nenhum segredo é impresso.

Uso no ambiente seguro onde DATABASE_URL já existe:
  python tools/sincronizar_ativo.py /caminho/privado/foto.png \
      --nome "Família reunida na entrada" --categoria familia-exata \
      --origem "pacote autorizado do Andre" --direitos-confirmados
"""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("arquivo")
    parser.add_argument("--nome", required=True)
    parser.add_argument("--categoria", default="autorizado")
    parser.add_argument("--origem", default="")
    parser.add_argument("--direitos-confirmados", action="store_true")
    args = parser.parse_args()
    url = os.getenv("DATABASE_URL", "").strip()
    if not app.database_url_valida(url):
        raise SystemExit("DATABASE_URL Postgres válida ausente no ambiente seguro.")
    bruto = Path(args.arquivo).read_bytes()
    miniatura, largura, altura = app.gerar_miniatura_webp(bruto)
    ativo_id = app._id_ativo(bruto, Path(args.arquivo).name)
    metadados = {"id": ativo_id, "nome": args.nome[:160], "arquivo": Path(args.arquivo).name[:180], "categoria": args.categoria[:60],
                 "origem": args.origem[:200],
                 "direitos_confirmados": bool(args.direitos_confirmados),
                 "original_sha256": hashlib.sha256(bruto).hexdigest(),
                 "miniatura_largura": largura, "miniatura_altura": altura,
                 "miniatura_bytes": len(miniatura),
                 "sincronizado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    banco = app.Banco(url, producao=True)
    estado = app.normalizar_estado(banco.get("estado", app.estado_padrao()))
    if len(estado.get("ativos", [])) >= app.MAX_ATIVOS and \
            not any(a.get("id") == ativo_id for a in estado["ativos"]):
        raise SystemExit("Limite de ativos privados atingido.")
    banco.salvar_ativo(ativo_id, metadados, miniatura)
    estado["ativos"] = [a for a in estado.get("ativos", []) if a.get("id") != ativo_id] + [metadados]
    banco.set("estado", estado)
    print(f"Ativo sincronizado: {ativo_id} miniatura {largura}x{altura} {len(miniatura)} bytes.")


if __name__ == "__main__":
    main()
