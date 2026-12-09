from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
CAMINHO_ATLETAS = PASTA / "data" / "atletas"
CAMINHO_SAIDA = PASTA / "config" / "academias_para_curar.csv"

CIDADES_RS = ["porto alegre", "poa", "caxias", "pelotas", "passo fundo", "canoas",
              "santa maria", "novo hamburgo", "gravataí"]
SIGLAS_RS = ["rs"]
CIDADES_FORA = ["florianópolis", "floripa", "joinville", "criciúma", "tubarão", "palhoça",
                "curitiba", "maringá", "argentina", "europe", "rio de janeiro", "paraná"]
SIGLAS_FORA = ["sc", "sp", "pr", "rj"]
REDES = ["gracie barra", "alliance", "checkmat", "nova união", "gf team", "gfteam",
         "atos", "carlson gracie", "ns brotherhood", "zenith"]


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


def sugerir_uf(nome):
    """Sugere a UF pelo nome: RS, outro, rede ou vazio (decisão manual)."""
    nome = nome.lower()
    palavras = nome.split()
    if any(c in nome for c in CIDADES_RS) or any(s in palavras for s in SIGLAS_RS):
        return "RS"
    elif any(c in nome for c in CIDADES_FORA) or any(s in palavras for s in SIGLAS_FORA):
        return "outro"
    elif any(rede in nome for rede in REDES):
        return "rede"
    else:
        return ""


if __name__ == "__main__":
    atletas = carregar_atletas()
    resumo = resumir_por_academia(atletas)
    resumo["uf"] = resumo["academia"].apply(sugerir_uf)
    resumo.to_csv(CAMINHO_SAIDA, index=False)
    print(f"{len(resumo)} academias salvas em {CAMINHO_SAIDA}")
    print(resumo.head(20).to_string())

