"""Monta o site estático em _site/: copia site/ e os JSONs de data/gold/ para _site/data/.

Uso local:
    python montar_site.py
    python -m http.server -d _site 8000

No GitHub Actions, o workflow .github/workflows/pages.yml roda este script e publica _site/.
"""

import shutil
from pathlib import Path

PASTA = Path(__file__).parent
ORIGEM_SITE = PASTA / "site"
ORIGEM_DADOS = PASTA / "data" / "gold"
DESTINO = PASTA / "_site"


def montar():
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    shutil.copytree(ORIGEM_SITE, DESTINO)

    jsons = sorted(ORIGEM_DADOS.glob("*.json"))
    if not jsons:
        raise SystemExit(f"Nenhum JSON em {ORIGEM_DADOS}. Rode analisar.py antes.")
    (DESTINO / "data").mkdir()
    for arquivo in jsons:
        shutil.copy2(arquivo, DESTINO / "data" / arquivo.name)

    print(f"Site montado em {DESTINO} com {len(jsons)} arquivos de dados.")


if __name__ == "__main__":
    montar()
