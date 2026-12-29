"""Backup/restauração lógica do estado, sem imprimir DATABASE_URL ou segredo.

Uso no ambiente seguro onde DATABASE_URL já existe:
  python tools/backup_estado.py exportar backup-privado.json
  python tools/backup_estado.py restaurar backup-privado.json --confirmar-restauracao

O arquivo contém estado operacional e deve ficar privado, fora do Git.
Para backup físico completo do Postgres, prefira também o backup gerenciado
do Render/pg_dump no ambiente autorizado. Nunca cole URL ou arquivo em chat.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("acao", choices=["exportar", "restaurar"])
    parser.add_argument("arquivo")
    parser.add_argument("--confirmar-restauracao", action="store_true")
    args = parser.parse_args()
    url = os.getenv("DATABASE_URL", "").strip()
    if not app.database_url_valida(url):
        raise SystemExit("DATABASE_URL Postgres válida ausente no ambiente seguro.")
    banco = app.Banco(url, producao=True)
    caminho = Path(args.arquivo)
    if args.acao == "exportar":
        caminho.write_text(json.dumps(app.exportar_backup(banco), ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup lógico exportado para arquivo privado.")
        return
    if not args.confirmar_restauracao:
        raise SystemExit("Restauração exige --confirmar-restauracao.")
    backup = json.loads(caminho.read_text(encoding="utf-8"))
    app.restaurar_backup(banco, backup)
    print("Backup lógico restaurado.")


if __name__ == "__main__":
    main()
