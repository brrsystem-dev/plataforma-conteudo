"""Sincroniza em lote as miniaturas privadas da galeria catalogada (até 94).

Originais ficam fora do repositório e do banco. A ferramenta lê os arquivos
das raízes locais informadas, gera WebP de até 480px e grava só miniatura e
metadados no Postgres do ambiente seguro. Progresso e erros vão para stdout,
sem imprimir DATABASE_URL ou qualquer segredo.

Exemplo no ambiente seguro:
  python tools/sincronizar_galeria.py --raiz /caminho/privado/familia \
      --raiz /caminho/privado/avatar --direitos-confirmados
  python tools/sincronizar_galeria.py --raiz /caminho/privado --dry-run
"""
import argparse
import base64
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


def localizar(raizes):
    encontrados = {}
    for raiz in raizes:
        for caminho in Path(raiz).rglob("*"):
            if caminho.is_file() and caminho.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                encontrados.setdefault(caminho.name, caminho)
    return encontrados


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raiz", action="append", required=True,
                        help="Pasta privada com originais; pode repetir.")
    parser.add_argument("--direitos-confirmados", action="store_true")
    parser.add_argument("--origem", default="pacote autorizado do Andre")
    parser.add_argument("--dry-run", action="store_true",
                        help="Só confere catálogo, arquivos e tamanho estimado das miniaturas.")
    args = parser.parse_args()

    catalogo = app.carregar_base().get("galeria", [])[:app.MAX_ATIVOS]
    encontrados = localizar(args.raiz)
    banco = estado = None
    if not args.dry_run:
        url = os.getenv("DATABASE_URL", "").strip()
        if not app.database_url_valida(url):
            raise SystemExit("DATABASE_URL Postgres válida ausente no ambiente seguro.")
        banco = app.Banco(url, producao=True)
        estado = app.normalizar_estado(banco.get("estado", app.estado_padrao()))

    ok = erros = total_bytes = 0
    for indice, item in enumerate(catalogo, 1):
        arquivo = item["arquivo"]
        caminho = encontrados.get(arquivo)
        if not caminho:
            erros += 1
            print(f"[{indice}/{len(catalogo)}] ERRO {arquivo}: original não encontrado nas raízes informadas.")
            continue
        try:
            bruto = caminho.read_bytes()
            if args.dry_run:
                miniatura, largura, altura = app.gerar_miniatura_webp(bruto)
                total_bytes += len(miniatura)
                print(f"[{indice}/{len(catalogo)}] OK {arquivo}: WebP {largura}x{altura}, {len(miniatura)} bytes.")
            else:
                metadados, atualizado = app.sincronizar_ativo(banco, estado, {
                    "arquivo": arquivo, "nome": arquivo,
                    "categoria": item.get("categoria", "autorizado"),
                    "origem": args.origem,
                    "direitos_confirmados": args.direitos_confirmados,
                    "imagem_base64": base64.b64encode(bruto).decode(),
                })
                total_bytes += metadados["miniatura_bytes"]
                print(f"[{indice}/{len(catalogo)}] OK {arquivo}: "
                      f"{'atualizada' if atualizado else 'sincronizada'}, "
                      f"{metadados['miniatura_bytes']} bytes.")
            ok += 1
        except (OSError, ValueError) as exc:
            erros += 1
            print(f"[{indice}/{len(catalogo)}] ERRO {arquivo}: {exc}")
    if not args.dry_run:
        banco.set("estado", estado)
        uso = banco.uso_miniaturas()
        print(f"Uso privado: {uso['ativos']}/{uso['limite_ativos']} ativos, "
              f"{uso['miniaturas_bytes']}/{uso['limite_bytes']} bytes.")
    print(f"Resumo: {ok} ok, {erros} erro(s), {total_bytes} bytes de miniaturas. "
          "Originais não foram copiados para o repositório nem para o banco.")
    if total_bytes > app.MAX_MINIATURAS_TOTAL_BYTES:
        raise SystemExit("Total estimado acima do limite seguro do Neon.")
    return 1 if erros else 0


if __name__ == "__main__":
    raise SystemExit(main())
