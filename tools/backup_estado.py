"""Backup/restauração lógica isolada, sem imprimir DATABASE_URL ou segredo.

Procedimento P0.1 (custo zero, sem tocar produção na prova):
  1. Exportar backup privado do Postgres:
       python tools/backup_estado.py exportar backup-privado.json
  2. Provar restauração isolada (exporta em memória, restaura em SQLite
     temporário, confere checksum, peças, ativos e miniaturas; produção
     só é lida, nunca escrita):
       python tools/backup_estado.py provar-isolado
  3. Restaurar de verdade só em banco de destino autorizado, com confirmação:
       python tools/backup_estado.py restaurar backup-privado.json --confirmar-restauracao

O arquivo contém estado operacional e miniaturas privadas; fica fora do Git
e de chat. Original de imagem nunca entra no backup. Nunca cole URL em chat.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


def banco_producao():
    url = os.getenv("DATABASE_URL", "").strip()
    if not app.database_url_valida(url):
        raise SystemExit("DATABASE_URL Postgres válida ausente no ambiente seguro.")
    return app.Banco(url, producao=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("acao", choices=["exportar", "restaurar", "provar-isolado"])
    parser.add_argument("arquivo", nargs="?")
    parser.add_argument("--confirmar-restauracao", action="store_true")
    args = parser.parse_args()
    banco = banco_producao()
    if args.acao == "provar-isolado":
        print(json.dumps(app.provar_backup_isolado(banco), ensure_ascii=False))
        return
    if not args.arquivo:
        raise SystemExit("Informe o arquivo privado de backup.")
    caminho = Path(args.arquivo)
    if args.acao == "exportar":
        caminho.write_text(json.dumps(app.exportar_backup(banco), ensure_ascii=False, indent=2),
                           encoding="utf-8")
        print("Backup lógico exportado para arquivo privado.")
        return
    if not args.confirmar_restauracao:
        raise SystemExit("Restauração exige --confirmar-restauracao.")
    backup = json.loads(caminho.read_text(encoding="utf-8"))
    app.restaurar_backup(banco, backup)
    print("Backup lógico restaurado.")


if __name__ == "__main__":
    main()
