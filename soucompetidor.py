"""Coleta os rankings anuais POR EQUIPE de organizações gaúchas no SouCompetidor.

Serve para descobrir quais academias competem no circuito do RS. A aba de equipes
só traz nome da equipe e medalhas: nenhum dado de atleta é lido ou salvo.
"""
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

PASTA = Path(__file__).parent
CAMINHO_RANKINGS = PASTA / "config" / "rankings_rs.json"
CAMINHO_SAIDA = PASTA / "data" / "equipes_rs.parquet"


def carregar_rankings(caminho=CAMINHO_RANKINGS):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


class RankingEquipesCollector:
    BASE_URL = "https://soucompetidor.com.br/pt-br/ranking/ranking-idade/{id}/1"
    HEADERS = {"User-Agent": "sul-brasileiro-jj-tracker/0.1 (projeto pessoal de portfolio)"}
    PAUSA_SEGUNDOS = 2

    def __init__(self, ranking_id, organizador, temporada):
        self.ranking_id = ranking_id
        self.organizador = organizador
        self.temporada = temporada
        self.url = self.BASE_URL.format(id=ranking_id)

    def buscar_pagina(self, pagina):
        time.sleep(self.PAUSA_SEGUNDOS)  # educação com o servidor: uma requisição a cada 2s
        response = requests.get(self.url, params={"page": pagina}, headers=self.HEADERS, timeout=30)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")

    def contar_paginas(self, soup):
        """Lê os links de paginação (?page=N) e devolve o maior N."""
        paginas = [1]
        for link in soup.find_all("a", href=True):
            if f"/ranking-idade/{self.ranking_id}/1" in link["href"]:
                achado = re.search(r"page=(\d+)", link["href"])
                if achado:
                    paginas.append(int(achado.group(1)))
        return max(paginas)

    def parsear_equipes(self, soup):
        equipes = []
        for card in soup.find_all("div", class_="card-black-list"):
            posicao = card.find("h4").get_text(strip=True)          # "1º LUGAR"
            pontos = card.find(string=re.compile("PTS"))             # "1287,00 PTS"
            equipes.append({
                "posicao": int(posicao.split("º")[0]),
                "equipe": card.find("h5").get_text(strip=True),
                "ouro": self._medalhas(card, "ouro"),
                "prata": self._medalhas(card, "prata"),
                "bronze": self._medalhas(card, "bronze"),
                "pontos": float(pontos.replace("PTS", "").strip().replace(",", ".")),
            })
        return equipes

    def _medalhas(self, card, tipo):
        """A medalha vem como <p><span class="plaquinha ouro">O</span> OURO 188</p>."""
        plaquinha = card.find("span", class_=tipo)
        return int(plaquinha.parent.get_text(" ", strip=True).split()[-1])

    def coletar(self):
        primeira = self.buscar_pagina(1)
        total_paginas = self.contar_paginas(primeira)
        equipes = self.parsear_equipes(primeira)

        for pagina in range(2, total_paginas + 1):
            equipes += self.parsear_equipes(self.buscar_pagina(pagina))

        for equipe in equipes:
            equipe["ranking_id"] = self.ranking_id
            equipe["organizador"] = self.organizador
            equipe["temporada"] = self.temporada
        return equipes


if __name__ == "__main__":
    todas_equipes = []
    falhas = []

    for ranking in carregar_rankings():
        try:
            coletor = RankingEquipesCollector(ranking["id"], ranking["organizador"], ranking["temporada"])
            equipes = coletor.coletar()
            todas_equipes += equipes
            print(f"{ranking['organizador']} {ranking['temporada']}: {len(equipes)} equipes")
        except Exception as erro:
            print(f"{ranking['organizador']} {ranking['temporada']}: FALHOU -> {type(erro).__name__}: {erro}")
            falhas.append(f"{ranking['organizador']} {ranking['temporada']}")

    # Com um ranking faltando, a classificação mudaria por falta de dado, não por mudança real.
    # Então, se algo falhou, mantém o arquivo anterior e encerra com erro.
    if falhas:
        raise SystemExit(f"Falharam {len(falhas)} rankings: {falhas}. Arquivo anterior mantido.")

    # arquivo único (sem partição): cada execução substitui o anterior, sem duplicar
    pd.DataFrame(todas_equipes).to_parquet(CAMINHO_SAIDA, index=False)
    print(f"Salvo: {len(todas_equipes)} linhas em {CAMINHO_SAIDA}")
