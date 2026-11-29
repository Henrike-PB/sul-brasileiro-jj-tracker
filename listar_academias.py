from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
CAMINHO_ATLETAS = PASTA / "data" / "atletas"
CAMINHO_SAIDA = PASTA / "config" / "academias_para_curar.csv"


def carregar_atletas():
    atletas = pd.read_parquet(CAMINHO_ATLETAS)
    atletas["posicao"] = atletas["posicao"].astype(int)   # "1" (texto) vira 1 (número)
    atletas["ano"] = atletas["ano"].astype(int)
    return atletas


def resumir_por_academia(atletas):
    """Conta pódios, ouros e anos de participação por academia, da maior para a menor."""
    resumo = atletas.groupby("academia").agg(
        podios=("posicao", "count"),
        ouros=("posicao", lambda x: (x == 1).sum()),
        anos=("ano", "nunique"),
        primeiro_ano=("ano", "min"),
        ultimo_ano=("ano", "max")
    ).reset_index()
    resumo = resumo.sort_values("podios", ascending=False)
    return resumo


if __name__ == "__main__":
    atletas = carregar_atletas()
    resumo = resumir_por_academia(atletas)
    resumo["uf"] = ""   # vazia pq a curadoria é feita no CSV (RS / outro / rede / ?)
    resumo.to_csv(CAMINHO_SAIDA, index=False)
    print(f"{len(resumo)} academias salvas em {CAMINHO_SAIDA}")
    print(resumo.head(20).to_string())