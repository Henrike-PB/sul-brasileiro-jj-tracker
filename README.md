# Sul-Brasileiro de Jiu-Jitsu: o RS no pódio

Pipeline de dados que coleta os resultados do **Campeonato Sul-Brasileiro de Jiu-Jitsu**
(CBJJ/IBJJF) de 2012 a 2026, identifica quais academias são do **Rio Grande do Sul** e mede o
desempenho gaúcho ao longo das edições.

O resultado oficial traz o nome da academia de cada atleta, mas não o estado dela. A parte
central do projeto é inferir essa origem com uma segunda fonte e validar a inferência.

**Site com os gráficos:** https://henrike-pb.github.io/sul-brasileiro-jj-tracker/

## Principais achados

- **12 edições, 8.116 pódios e 632 academias.** Não houve Sul-Brasileiro em 2017, 2018 e 2021.
- **38 academias gaúchas somam 639 pódios (7,9%)**, sendo 224 ouros.
- **A participação gaúcha caiu e voltou a subir.** Entre 2012 e 2016, o RS teve de 10% a 16% dos
  pódios. Entre 2019 e 2022, ficou entre 4% e 5%. Em 2026, chegou a 8,0% (77 pódios).
- **No mesmo período, as redes nacionais cresceram:** tinham 29% dos pódios em 2012, passaram de
  50% em 2019 e 2020 e hoje estão em torno de 43%.
  Uma hipótese que os dados sugerem, mas não provam: parte das academias locais passou a
  competir sob uma rede. A Guetho, por exemplo, hoje se chama "Atos Guetho". Ela some do
  Sul-Brasileiro entre 2019 e 2022, justamente quando a Atos passa a aparecer em todas as edições.
- **Melhores campanhas gaúchas no ranking de academias:** a Guetho foi **campeã geral em 2015**,
  e a Scorpyon ficou em **6º lugar em 2026**, a melhor colocação gaúcha desde 2015.
- **O RS vai melhor nas faixas de base.** Tem 12,0% dos pódios na faixa branca e 6,2% na preta.

| Academia gaúcha | Ouros | Pratas | Bronzes | Pódios | Edições |
| --- | --- | --- | --- | --- | --- |
| Scorpyon Jiu-Jitsu | 54 | 33 | 44 | 131 | 2013–2026 |
| Guetho Jiu-Jitsu | 37 | 27 | 34 | 98 | 2012–2023 |
| Julio Secco | 23 | 15 | 21 | 59 | 2012–2026 |
| Sul Jiu-Jitsu | 17 | 16 | 14 | 47 | 2012–2026 |
| Garra Team | 16 | 4 | 15 | 35 | 2012–2026 |
| Equipe A | 15 | 17 | 23 | 55 | 2016–2026 |
| Drill BJJ | 13 | 6 | 17 | 36 | 2015–2026 |
| JA Jiu-Jitsu | 10 | 10 | 19 | 39 | 2016–2026 |

## Pipeline

```mermaid
flowchart LR
    A[cbjj.com.br<br/>resultados por edição] -->|parser.py| B[(data/atletas<br/>data/academias<br/>Parquet por ano)]
    C[SouCompetidor<br/>rankings de equipes do RS] -->|soucompetidor.py| D[(data/equipes_rs.parquet)]
    B --> E[classificar_academias.py]
    D --> E
    F[config/correcoes_academias.csv] --> E
    E --> G[(data/dim_academia.csv)]
    B --> H[analisar.py<br/>DuckDB]
    G --> H
    H --> I[(data/gold/*.json)]
    I -->|montar_site.py| J[site estático<br/>GitHub Pages]
```

| Etapa | Script | O que faz |
| --- | --- | --- |
| Edições | `descobrir_edicoes.py` | Lê a página pública de resultados da CBJJ e adiciona em `config/campeonatos.json` o ID de cada edição nova do Sul-Brasileiro. Nunca troca um ano que já está no config. |
| Coleta | `parser.py` | Classe `SulBrasileiroCollector`. Lê os IDs de `config/campeonatos.json`, baixa o HTML de cada edição e extrai o ranking de academias e os pódios por categoria. Salva Parquet particionado por ano. |
| Segunda fonte | `soucompetidor.py` | Classe `RankingEquipesCollector`. Coleta os rankings anuais **por equipe** da FJJ-RS (2019–2026), do Pro RS (2025–2026) e da Copa Sul - RS, listados em `config/rankings_rs.json`. Lê só nome de equipe e medalhas, nunca dados de atletas. |
| Classificação | `classificar_academias.py` | Cruza os nomes das duas fontes e classifica cada academia como **RS**, **rede**, **fora** ou **incerta**, gravando o motivo de cada decisão. |
| Análise | `analisar.py` | Faz consultas SQL no DuckDB direto sobre os Parquet e o CSV e gera JSONs agregados para visualização. |
| Site | `site/` + `montar_site.py` | Página estática (HTML, CSS e JS sem framework) que lê os JSONs de `data/gold/` e desenha os gráficos em SVG, com modo claro/escuro, tooltip no mouse e no teclado e tabela para cada gráfico. Publicada pelo workflow `.github/workflows/pages.yml` a cada push na `main`. |

## Como as academias foram classificadas

A regra é aplicada nesta ordem, e a primeira que valer decide:

1. Correção manual, sempre com fonte, em `config/correcoes_academias.csv`.
2. O nome cita uma cidade ou a sigla do RS (ex.: "Dream Art Porto Alegre"): **RS**.
3. O nome cita outro estado ou país (ex.: "Rilion Gracie Florianópolis - SC"): **fora**.
4. É uma rede nacional (Gracie Barra, Alliance, CheckMat...): **rede**.
5. Tem **presença forte no circuito gaúcho**, ou seja, aparece em 2 ou mais rankings gaúchos
   **e** tem 10 ou mais medalhas neles: **RS**.
6. Aparece no circuito gaúcho, mas pouco: **incerta**.
7. Nunca aparece no circuito gaúcho: **fora**.

Para comparar nomes entre as fontes, cada nome vira uma chave normalizada, sem acento, sem
espaço e sem palavras genéricas. Assim, "Scorpyon Jiu-Jitsu" e "SCORPYON JIU JITSU" viram a
mesma chave, "scorpyon".

**Validação:** duas amostras de academias foram verificadas às cegas por pesquisa na web. Na
primeira, a regra original acertou 14 de 18 casos verificáveis, e os erros levaram ao critério de
medalhas. Na segunda, com 20 academias novas, a regra ajustada acertou **17 de 20 (85%)**. Os
erros eram duas redes que faltavam na lista e uma academia do PR que compete muito no RS, e todos
foram corrigidos. O método, os resultados e as ressalvas estão em
[`docs/validacao_classificacao.md`](docs/validacao_classificacao.md).

### Limitações

- **"RS" quer dizer "compete com frequência no circuito gaúcho"**, não o endereço da academia.
- **As redes nacionais (45% dos pódios) não são separadas por estado.** O resultado oficial não
  diz de qual filial é cada atleta, então os números do RS são um **piso**.
- **O circuito gaúcho coberto começa em 2019.** Uma academia gaúcha que parou de competir antes
  disso pode aparecer como "fora", o que subestima o RS nas primeiras edições.
- **Visitantes frequentes e redes novas escapam da regra.** Uma academia de outro estado com muitas
  medalhas no circuito gaúcho passa como RS, e uma rede que ainda não está na lista é tratada como
  academia independente. Esses casos só saem com correção manual.

## Dados gerados (`data/gold/`)

| Arquivo | Conteúdo |
| --- | --- |
| `resumo_por_ano.json` | Pódios por edição, com pódios e ouros do RS e a divisão em % entre RS, rede, fora e incerta |
| `academias_rs.json` | Quadro de medalhas de cada academia gaúcha: ouros, pratas, bronzes, pódios na faixa preta, edições e motivo da classificação |
| `academias_rs_por_ano.json` | Série de pódios e ouros por academia gaúcha e edição |
| `rs_no_top10.json` | Academias gaúchas no top 10 do ranking oficial de cada edição |
| `rs_por_faixa.json` | Participação gaúcha nos pódios por faixa |

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python parser.py                       # ~30 s: 12 edições, com pausa entre requisições
python soucompetidor.py                # ~2 min: 10 rankings, com pausa de 2 s
python classificar_academias.py
python analisar.py

python montar_site.py                  # copia site/ e data/gold/ para _site/
python -m http.server -d _site 8000    # abre em http://localhost:8000
```

Rodar de novo com os mesmos dados não gera diff: cada partição do Parquet é substituída com
nome fixo, e as consultas têm ordem com desempate.

## Atualização automática

O workflow [`atualizar-dados.yml`](.github/workflows/atualizar-dados.yml) roda no dia 1 de cada
mês (e à mão, em *Actions → Atualizar dados → Run workflow*). Ele recoleta as duas fontes,
reclassifica as academias e regera `data/gold/`. Se algo mudou, sobe uma branch `dados/...` e abre
um PR para a `dev` com um resumo feito por [`resumir_mudancas.py`](resumir_mudancas.py): pódios
por categoria antes e depois, academias que mudaram de categoria e academias novas. Se o repo não
permitir que o Actions crie PRs, ele abre uma issue com esse resumo e o link para abrir o PR.
Quando os dados chegam à `main`, o site é publicado de novo.

- **Nova edição do Sul-Brasileiro:** o workflow roda antes o
  [`descobrir_edicoes.py`](descobrir_edicoes.py), que lê a página pública de resultados da CBJJ
  (`cbjj.com.br/events/results`), acha o ID da edição nova e adiciona em `config/campeonatos.json`.
  A edição entra no mesmo PR dos dados, assim que o resultado for publicado. Um ano que já está no
  config nunca é trocado: se o ID do site divergir, o script só avisa.
- **Nova temporada do circuito gaúcho:** adicione o ranking em `config/rankings_rs.json`.
- Se alguma edição ou ranking falhar na coleta, o workflow para com erro e nenhum PR é aberto.
  Assim, uma falha de rede não vira mudança de classificação.

## Fontes e uso responsável

- **Resultados:** páginas públicas de resultados da CBJJ (`cbjj.com.br/events/{id}/results`).
- **Circuito gaúcho:** rankings públicos de equipes do SouCompetidor. O `robots.txt` do site
  permite o acesso, e os termos de uso não proíbem a coleta. O coletor se identifica no
  User-Agent, espera 2 segundos entre requisições e lê só nomes de equipe e medalhas.
- O cadastro de academias da CBJJ/IBJJF, que tem endereços, **não foi usado**: a API recusa
  acesso automatizado e os detalhes ficam atrás de captcha.

## Stack

Python · requests · BeautifulSoup · pandas · Parquet (pyarrow) · DuckDB · HTML/CSS/JS + SVG · GitHub Actions + Pages
