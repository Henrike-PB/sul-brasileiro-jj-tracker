"""Classifica cada academia do Sul-Brasileiro em: RS, rede, fora ou incerta.

Regra (aplicada nesta ordem, a primeira que valer decide):
  1. correção manual em config/correcoes_academias.csv;
  2. o nome cita cidade/sigla do RS                  -> RS;
  3. o nome cita cidade/sigla de outro estado ou país -> fora;
  4. o nome é de uma rede nacional                    -> rede;
  5. presença forte no circuito gaúcho (SouCompetidor):
     2+ rankings E 10+ medalhas                        -> RS;
  6. aparece no circuito gaúcho, mas pouco            -> incerta;
  7. nunca aparece no circuito gaúcho                 -> fora.

"RS" aqui quer dizer "compete com frequência no circuito gaúcho": é uma aproximação, não um
endereço. O mínimo de medalhas separa academias daqui de visitantes (ex.: Ataque Duplo, de
Florianópolis, tem 106 pódios no Sul-Brasileiro mas só 4 medalhas no circuito gaúcho).
Validação por amostra: docs/validacao_classificacao.md.
"""
import difflib
import re
import unicodedata
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
CAMINHO_ATLETAS = PASTA / "data" / "atletas"
CAMINHO_EQUIPES_RS = PASTA / "data" / "equipes_rs.parquet"   # gerado pelo soucompetidor.py
CAMINHO_CORRECOES = PASTA / "config" / "correcoes_academias.csv"
CAMINHO_SAIDA = PASTA / "data" / "dim_academia.csv"

# presença mínima no circuito gaúcho para a academia contar como RS
MINIMO_RANKINGS_RS = 2
MINIMO_MEDALHAS_RS = 10
# palavras que não ajudam a identificar a academia ("Guigo JJ" e "GUIGO BJJ" viram "guigo")
PALAVRAS_GENERICAS = {"jiu", "jitsu", "jiujitsu", "jj", "bjj", "team", "equipe", "academia",
                      "brazilian", "association", "associacao", "school"}

CIDADES_RS = ["porto alegre", "poa", "caxias", "pelotas", "passo fundo", "canoas",
              "santa maria", "novo hamburgo", "gravataí"]
SIGLAS_RS = ["rs"]
CIDADES_FORA = ["florianópolis", "floripa", "joinville", "criciúma", "tubarão", "palhoça",
                "curitiba", "maringá", "argentina", "europe", "rio de janeiro", "paraná"]
SIGLAS_FORA = ["sc", "sp", "pr", "rj"]
REDES = ["gracie barra", "alliance", "checkmat", "nova união", "gf team", "gfteam",
         "atos", "carlson gracie", "ns brotherhood", "zenith",
         "rilion gracie", "gracie humaita", "cicero costha",
         "de la riva", "dream art", "dreamart",
         "guigo", "sylvio behring"]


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
    # desempate pelo nome, para o CSV sair sempre na mesma ordem
    resumo = resumo.sort_values(["podios", "academia"], ascending=[False, True])
    return resumo


def classificar_pelo_nome(nome):
    """Olha só o nome: RS, fora, rede ou vazio (o nome não diz nada)."""
    nome = nome.lower()
    palavras = nome.split()
    if any(c in nome for c in CIDADES_RS) or any(s in palavras for s in SIGLAS_RS):
        return "RS"
    elif any(c in nome for c in CIDADES_FORA) or any(s in palavras for s in SIGLAS_FORA):
        return "fora"
    elif any(rede in nome for rede in REDES):
        return "rede"
    else:
        return ""


def normalizar_nome(nome):
    """Chave para comparar nomes entre fontes: sem acento, minúsculo, sem palavras genéricas
    e sem espaços.

    Ex.: "Scorpyon Jiu-Jitsu" e "SCORPYON JIU JITSU" viram "scorpyon";
         "De La Riva JJ" e "DELARIVA" viram "delariva".
    """
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    palavras = re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).split()
    chave = "".join(p for p in palavras if p not in PALAVRAS_GENERICAS)
    return chave or "".join(palavras)   # se sobrar nada (ex.: "Team"), usa o nome inteiro


def carregar_equipes_rs():
    """Uma linha por equipe dos rankings gaúchos: em quantos rankings aparece e quantas medalhas tem."""
    equipes = pd.read_parquet(CAMINHO_EQUIPES_RS)
    equipes["chave"] = equipes["equipe"].apply(normalizar_nome)
    equipes["medalhas"] = equipes["ouro"] + equipes["prata"] + equipes["bronze"]
    return equipes.groupby("chave").agg(
        rankings_rs=("ranking_id", "nunique"),
        medalhas_rs=("medalhas", "sum"),
        nome_rs=("equipe", "first"),
    )


def carregar_correcoes():
    """Correções manuais, com fonte: academia -> categoria."""
    correcoes = pd.read_csv(CAMINHO_CORRECOES, keep_default_na=False)
    return dict(zip(correcoes["academia"], correcoes["categoria"]))


def buscar_parecido(chave, equipes_rs):
    """Pista para correções futuras: o nome gaúcho mais parecido quando não há nome igual."""
    if chave in equipes_rs.index:
        return ""
    parecidos = difflib.get_close_matches(chave, equipes_rs.index, n=1, cutoff=0.8)
    if not parecidos:
        return ""
    melhor = equipes_rs.loc[parecidos[0]]
    return f"{melhor['nome_rs']} ({melhor['rankings_rs']} rankings)"


def classificar(nome, rankings_rs, medalhas_rs, correcoes):
    """Aplica a regra do topo do arquivo. Devolve (categoria, motivo)."""
    if nome in correcoes:
        return correcoes[nome], "correção manual"

    pelo_nome = classificar_pelo_nome(nome)
    if pelo_nome == "RS":
        return "RS", "nome cita cidade/sigla do RS"
    if pelo_nome == "fora":
        return "fora", "nome cita outro estado/país"
    if pelo_nome == "rede":
        return "rede", "rede nacional"

    if rankings_rs >= MINIMO_RANKINGS_RS and medalhas_rs >= MINIMO_MEDALHAS_RS:
        return "RS", "presença forte no circuito gaúcho"
    if rankings_rs >= 1:
        return "incerta", "aparece pouco no circuito gaúcho"
    return "fora", "nunca aparece no circuito gaúcho"


if __name__ == "__main__":
    atletas = carregar_atletas()
    resumo = resumir_por_academia(atletas)

    equipes_rs = carregar_equipes_rs()
    correcoes = carregar_correcoes()
    chaves = resumo["academia"].apply(normalizar_nome)
    resumo["rankings_rs"] = chaves.map(equipes_rs["rankings_rs"]).fillna(0).astype(int)
    resumo["medalhas_rs"] = chaves.map(equipes_rs["medalhas_rs"]).fillna(0).astype(int)

    resultado = [classificar(nome, rankings, medalhas, correcoes)
                 for nome, rankings, medalhas
                 in zip(resumo["academia"], resumo["rankings_rs"], resumo["medalhas_rs"])]
    resumo["categoria"] = [categoria for categoria, _ in resultado]
    resumo["motivo"] = [motivo for _, motivo in resultado]

    # pista de nome parecido só para quem ficou fora/incerta (ajuda a achar correções)
    resumo["parecido_rs"] = ""
    sem_rs = resumo["categoria"].isin(["fora", "incerta"])
    resumo.loc[sem_rs, "parecido_rs"] = chaves[sem_rs].apply(buscar_parecido, equipes_rs=equipes_rs)

    resumo.to_csv(CAMINHO_SAIDA, index=False)
    print(f"{len(resumo)} academias salvas em {CAMINHO_SAIDA}\n")

    total_podios = resumo["podios"].sum()
    por_categoria = resumo.groupby("categoria").agg(academias=("academia", "count"),
                                                    podios=("podios", "sum"))
    por_categoria["% podios"] = (por_categoria["podios"] / total_podios * 100).round(1)
    print(por_categoria.sort_values("podios", ascending=False).to_string())
