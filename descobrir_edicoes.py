"""Descobre edições novas do Sul-Brasileiro e adiciona o ID em config/campeonatos.json.

A página pública de resultados da CBJJ (cbjj.com.br/events/results) lista cada campeonato numa
<section data-championship-name="..."> com um link por ano: /events/{id}/results. Este script lê
a seção do Sul-Brasileiro com kimono e grava os anos que ainda não estão no config.

- Só entra edição com resultado publicado (a página lista resultados, não o calendário).
- 2009 a 2011 usam um formato antigo de link, sem ID, e ficam de fora.
- Um ano que já está no config nunca é sobrescrito; se o ID do site for outro, o script avisa.

Uso:
    python descobrir_edicoes.py
"""

import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

PASTA = Path(__file__).parent
CAMINHO_CAMPEONATOS = PASTA / "config" / "campeonatos.json"
URL_RESULTADOS = "https://cbjj.com.br/events/results"
HEADERS = {"User-Agent": "sul-brasileiro-jj-tracker/0.1 (projeto pessoal de portfolio)"}
NOME_CAMPEONATO = "Campeonato Sul Brasileiro de Jiu-Jitsu"  # o "Sem Kimono" é outra seção
PADRAO_LINK = re.compile(r"/events/(\d+)/results/?$")


def buscar_pagina():
    response = requests.get(URL_RESULTADOS, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.text


def extrair_edicoes(html):
    """Devolve {ano: id} das edições do Sul-Brasileiro que têm link com ID."""
    soup = BeautifulSoup(html, "html.parser")
    secoes = [s for s in soup.select("section[data-championship-name]")
              if s["data-championship-name"].strip() == NOME_CAMPEONATO]
    if len(secoes) != 1:
        raise ValueError(f"esperava 1 seção '{NOME_CAMPEONATO}', achei {len(secoes)}: a página mudou?")

    edicoes = {}
    for link in secoes[0].select("a.event-year-result"):
        achado = PADRAO_LINK.search(link.get("href", ""))
        ano = link.get("data-y", "")
        if achado and ano.isdigit():
            edicoes[int(ano)] = int(achado.group(1))
    return edicoes


def carregar_config(caminho=CAMINHO_CAMPEONATOS):
    with open(caminho, encoding="utf-8") as f:
        return {int(ano): champ_id for ano, champ_id in json.load(f).items()}


def salvar_config(campeonatos, caminho=CAMINHO_CAMPEONATOS):
    dados = {str(ano): campeonatos[ano] for ano in sorted(campeonatos)}
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2)
        f.write("\n")


def comparar(no_site, no_config):
    """Separa o que é novo do que diverge. Nunca altera um ano que já está no config."""
    novas = {ano: champ_id for ano, champ_id in no_site.items() if ano not in no_config}
    divergentes = {ano: (no_config[ano], champ_id) for ano, champ_id in no_site.items()
                   if ano in no_config and no_config[ano] != champ_id}
    return novas, divergentes


if __name__ == "__main__":
    no_site = extrair_edicoes(buscar_pagina())
    no_config = carregar_config()
    novas, divergentes = comparar(no_site, no_config)

    print(f"Edições no site: {len(no_site)} ({min(no_site)}–{max(no_site)}); no config: {len(no_config)}")
    for ano, (antigo, novo) in sorted(divergentes.items()):
        print(f"AVISO: {ano} está com ID {antigo} no config, mas o site mostra {novo}. Mantive o do config.")

    if novas:
        salvar_config({**no_config, **novas})
        for ano, champ_id in sorted(novas.items()):
            print(f"Edição nova: {ano} -> {champ_id} (https://cbjj.com.br/events/{champ_id}/results)")
    else:
        print("Nenhuma edição nova.")
