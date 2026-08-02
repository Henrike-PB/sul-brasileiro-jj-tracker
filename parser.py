import os
import requests
from bs4 import BeautifulSoup

class SulBrasileiroCollector:
    BASE_URL = "https://www.ibjjfdb.com/ChampionshipResults/{id}/PublicResults?lang=pt-BR"

    def __init__(self, championship_id, ano):
        self.championship_id = championship_id
        self.ano = ano
        self.url = self.BASE_URL.format(id=championship_id)
        self.html = None   #aqui ainda não buscou nada

    def buscar_html(self):
        response = requests.get(self.url)
        self.html = response.text
        return self.html

    def parsear_ranking_academias(self):
        academy = []
        soup = BeautifulSoup(self.html, 'html.parser')
        items = soup.find_all('div', class_='list-item')
        for item in items:
            position = item.find('div', class_='position')
            name = item.find('div', class_='name')
            points = item.find('div', class_='points')
            academy.append({
                'position': position.get_text(strip=True),
                'name': name.get_text(strip=True),
                'points': points.get_text(strip=True)
            })
        return academy

    def parsear_resultados_atletas(self):
        soup = BeautifulSoup(self.html, 'html.parser')
        container = soup.find('div', class_='col-athlete')

        resultados = []

        categorias = container.find_all('h4', class_='subtitle')

        for categoria_tag in categorias:
            nome_categoria = categoria_tag.get_text(strip=True)
            lista_da_categoria = categoria_tag.find_next_sibling('div', class_='list')
            atletas = lista_da_categoria.find_all('div', class_='athlete-item')

            for atleta in atletas:
                posicao = atleta.find('div', class_='position-athlete').get_text(strip=True)
                p = atleta.find('p')
                nome = p.contents[0].strip()
                academia = p.find('span').get_text(strip=True)

                resultados.append({
                    'categoria': nome_categoria,
                    'posicao': posicao,
                    'nome': nome,
                    'academia': academia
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

# coletor = SulBrasileiroCollector(championship_id=2377, ano=2024)
# coletor.buscar_html()
# print(coletor.html[:200])
# print(coletor.ano)


# academias = coletor.parsear_ranking_academias()
# print(len(academias))
# print(academias[:3])

# atletas = coletor.parsear_resultados_atletas()
# print(len(atletas))
# print(atletas[:3])

coletor2024 = SulBrasileiroCollector(championship_id=2377, ano=2024)
dados = coletor2024.coletar()
print(dados['ano'])
print(len(dados['academias']))
print(len(dados['atletas']))