"""Resume em markdown o que mudou na classificação desde um commit (por padrão, HEAD).

Usado pelo workflow de atualização para montar a descrição do PR, mas também serve localmente:
    python resumir_mudancas.py           # compara com o HEAD
    python resumir_mudancas.py origin/dev
"""

import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
ARQUIVO = "data/dim_academia.csv"
LIMITE_LINHAS = 30


def edicoes_novas(ref):
    """Anos que entraram em config/campeonatos.json desde o ref."""
    antes = subprocess.run(
        ["git", "show", f"{ref}:config/campeonatos.json"], cwd=PASTA, capture_output=True, text=True, check=True
    ).stdout
    depois = (PASTA / "config" / "campeonatos.json").read_text(encoding="utf-8")
    antes, depois = json.loads(antes), json.loads(depois)
    return {ano: depois[ano] for ano in sorted(depois) if ano not in antes}


def ler_versao(ref):
    conteudo = subprocess.run(
        ["git", "show", f"{ref}:{ARQUIVO}"], cwd=PASTA, capture_output=True, text=True, check=True
    ).stdout
    return pd.read_csv(io.StringIO(conteudo))


def tabela(df, colunas):
    linhas = ["| " + " | ".join(colunas) + " |", "| " + " | ".join("---" for _ in colunas) + " |"]
    for _, linha in df.head(LIMITE_LINHAS).iterrows():
        linhas.append("| " + " | ".join(str(linha[c]) for c in colunas) + " |")
    if len(df) > LIMITE_LINHAS:
        linhas.append(f"\n…e mais {len(df) - LIMITE_LINHAS}.")
    return "\n".join(linhas)


def resumir(ref="HEAD"):
    antes = ler_versao(ref)
    depois = pd.read_csv(PASTA / ARQUIVO)

    por_categoria = pd.DataFrame({
        "antes": antes.groupby("categoria")["podios"].sum(),
        "depois": depois.groupby("categoria")["podios"].sum(),
    }).fillna(0).astype(int).reset_index()

    juntas = depois.merge(antes[["academia", "categoria"]], on="academia", how="left", suffixes=("", "_antes"))
    mudaram = juntas[juntas["categoria_antes"].notna() & (juntas["categoria"] != juntas["categoria_antes"])]
    novas = juntas[juntas["categoria_antes"].isna()]

    partes = []
    novas_edicoes = edicoes_novas(ref)
    if novas_edicoes:
        linhas = [f"- **{ano}**: ID {champ_id} (https://cbjj.com.br/events/{champ_id}/results)"
                  for ano, champ_id in novas_edicoes.items()]
        partes += ["### Edições novas", "\n".join(linhas)]
    partes += ["### Pódios por categoria", tabela(por_categoria, ["categoria", "antes", "depois"])]
    if len(mudaram):
        partes += ["### Academias que mudaram de categoria",
                   tabela(mudaram, ["academia", "podios", "categoria_antes", "categoria", "motivo"])]
    if len(novas):
        partes += ["### Academias novas", tabela(novas, ["academia", "podios", "categoria", "motivo"])]
    if not len(mudaram) and not len(novas):
        partes.append("Nenhuma academia nova nem mudança de categoria.")
    incertas = novas[novas["categoria"] == "incerta"]
    if len(incertas):
        partes.append(f"⚠️ {len(incertas)} academia(s) nova(s) ficaram como **incerta**: vale conferir e, "
                      "se souber a origem, registrar em `config/correcoes_academias.csv`.")
    return "\n\n".join(partes)


if __name__ == "__main__":
    print(resumir(sys.argv[1] if len(sys.argv) > 1 else "HEAD"))
