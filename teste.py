import requests
from bs4 import BeautifulSoup

url = "https://www.ibjjfdb.com/ChampionshipResults/1826/PublicResults?lang=pt-BR"
response = requests.get(url)

# print(response.status_code)
# print(response.text[:1000])

# print("Resultados das Academias" in response.text)
# print("Gracie Barra" in response.text)

# idx = response.text.find("Resultados das Academias")
# print(response.text[idx - 300 : idx + 2000])


# soup = BeautifulSoup(response.text, 'html.parser')


def parser_academy_ranking(html):
    academy = []
    soup = BeautifulSoup(html, 'html.parser')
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

resultado = parser_academy_ranking(response.text)
print(len(resultado))
print(resultado)

# idx2 = response.text.find("Resultados dos Atletas")
# print(response.text[idx2 - 200 : idx2 + 2500])



def parser_athlete_results(html):
    soup = BeautifulSoup(html, 'html.parser')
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

resultado = parser_athlete_results(response.text)
print(len(resultado))
print(resultado[:5])