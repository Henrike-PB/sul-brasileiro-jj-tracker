import json
from pathlib import Path
import time

import requests
from bs4 import BeautifulSoup
import pandas as pd

CAMINHO_CAMPEONATOS = Path(__file__).parent / "config" / "campeonatos.json"


def carregar_campeonatos(caminho=CAMINHO_CAMPEONATOS):
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    return {int(ano): champ_id for ano, champ_id in dados.items()}


class SulBrasileiroCollector:
    BASE_URL = "https://cbjj.com.br/events/{id}/results"

    def __init__(self, championship_id, ano):
        self.championship_id = championship_id
        self.ano = ano
        self.url = self.BASE_URL.format(id=championship_id)
        self.html = None   #aqui ainda não buscou nada


    def buscar_html(self):
        response = requests.get(self.url, timeout=30)
        response.raise_for_status()
        self.html = response.text
        return self.html
    

    def parsear_ranking_academias(self):
        academias = []
        soup = BeautifulSoup(self.html, 'html.parser')
        primeira_secao = soup.find('h3', class_='category')   # find (singular) = só a primeira
        tabela = primeira_secao.find_next_sibling('table')

        for linha in tabela.find('tbody').find_all('tr'):
            academias.append({
                'position': linha.find('td', class_='place').get_text(strip=True),
                'name': linha.find('td', class_='name').get_text(strip=True),
                'points': linha.find('td', class_='points').get_text(strip=True),
            })
        return academias
    

    def parsear_resultados_atletas(self):
        resultados = []
        soup = BeautifulSoup(self.html, 'html.parser')
        secoes = soup.find_all('h3', class_='category')

        for secao in secoes[1:]:
            nome_categoria = secao.get_text(strip=True)
            tabela = secao.find_next_sibling('table')

            for linha in tabela.find('tbody').find_all('tr'):
                resultados.append({
                    'categoria': nome_categoria,
                    'posicao': linha.find('td', class_='place').get_text(strip=True),
                    'nome': linha.find('div', class_='athlete-name').get_text(strip=True),
                    'academia': linha.find('div', class_='academy-name').get_text(strip=True),
                })

        return resultados

    def coletar(self):
        self.buscar_html()
        return {
            'ano': self.ano,
            'championship_id': self.championship_id,
            'academias': self.parsear_ranking_academias(),
            'atletas': self.parsear_resultados_atletas(),
        }


if __name__ == "__main__":
    campeonatos = carregar_campeonatos()

    todas_academias = []
    todos_atletas = []

    for ano, champ_id in campeonatos.items():
        
        try:
            coletor = SulBrasileiroCollector(championship_id=champ_id, ano=ano)
            dados = coletor.coletar()

            for academia in dados['academias']:
                academia['ano'] = ano
                todas_academias.append(academia)

            for atleta in dados['atletas']:
                atleta['ano'] = ano
                todos_atletas.append(atleta)

            print(f"Ano: {dados['ano']}, Academias: {len(dados['academias'])}, Atletas: {len(dados['atletas'])}")
        except Exception as erro:
            print(f"{ano}: FALHOU -> {type(erro).__name__}: {erro}")

        time.sleep(2)  # Adiciona um pequeno atraso entre as requisições para evitar sobrecarga no servidor

        
    pd.DataFrame(todas_academias).to_parquet("data/academias", partition_cols=["ano"])
    pd.DataFrame(todos_atletas).to_parquet("data/atletas", partition_cols=["ano"])
    print(f"Salvo: {len(todas_academias)} academias, {len(todos_atletas)} atletas")
