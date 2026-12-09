"""Camada de análise: cruza os pódios do Sul-Brasileiro com a classificação das academias
e gera JSONs pequenos e já agregados em data/gold/, prontos para um front estático.

Entradas: data/atletas/ (parser.py), data/academias/ (parser.py), data/dim_academia.csv
(classificar_academias.py). Rode os três scripts antes deste.
"""
from pathlib import Path

import duckdb

PASTA = Path(__file__).parent
PASTA_GOLD = PASTA / "data" / "gold"

# Views: o DuckDB lê Parquet e CSV direto do disco, sem carregar nada antes.
VIEWS = f"""
CREATE VIEW atletas AS
SELECT * EXCLUDE (posicao), CAST(posicao AS INTEGER) AS posicao
FROM read_parquet('{PASTA}/data/atletas/*/*.parquet', hive_partitioning = true);

CREATE VIEW dim_academia AS
SELECT * FROM read_csv('{PASTA}/data/dim_academia.csv');

-- fato: um pódio por linha, com a origem da academia e a categoria quebrada em colunas
-- ("Masculino / Adulto / Preta / Leve (76,00kg)" -> genero, idade, faixa, peso)
CREATE VIEW fato_podio AS
SELECT a.ano, a.posicao, a.nome, a.academia,
       d.categoria AS origem,
       split_part(a.categoria, ' / ', 1) AS genero,
       split_part(a.categoria, ' / ', 2) AS idade,
       split_part(a.categoria, ' / ', 3) AS faixa,
       split_part(a.categoria, ' / ', 4) AS peso
FROM atletas a
LEFT JOIN dim_academia d USING (academia);

CREATE VIEW ranking_academias AS
SELECT r.ano, CAST(r.position AS INTEGER) AS posicao, r.name AS academia,
       CAST(r.points AS INTEGER) AS pontos, d.categoria AS origem
FROM read_parquet('{PASTA}/data/academias/*/*.parquet', hive_partitioning = true) r
LEFT JOIN dim_academia d ON d.academia = r.name;
"""

CONSULTAS = {
    # Quanto o RS pesa no pódio, ano a ano (e quanto pesam redes e academias de fora)
    "resumo_por_ano": """
        SELECT ano,
               count(*)                                         AS podios,
               count(*) FILTER (WHERE origem = 'RS')            AS podios_rs,
               count(*) FILTER (WHERE origem = 'RS' AND posicao = 1) AS ouros_rs,
               round(100 * avg((origem = 'RS')::INTEGER), 1)      AS pct_rs,
               round(100 * avg((origem = 'rede')::INTEGER), 1)    AS pct_rede,
               round(100 * avg((origem = 'fora')::INTEGER), 1)    AS pct_fora,
               round(100 * avg((origem = 'incerta')::INTEGER), 1) AS pct_incerta
        FROM fato_podio
        GROUP BY ano
        ORDER BY ano
    """,
    # Quadro de medalhas das academias gaúchas no Sul-Brasileiro (todas as edições)
    "academias_rs": """
        SELECT f.academia,
               count(*)                                   AS podios,
               count(*) FILTER (WHERE posicao = 1)        AS ouros,
               count(*) FILTER (WHERE posicao = 2)        AS pratas,
               count(*) FILTER (WHERE posicao = 3)        AS bronzes,
               count(*) FILTER (WHERE faixa = 'Preta')    AS podios_faixa_preta,
               count(DISTINCT ano)                        AS edicoes,
               min(ano)                                   AS primeira_edicao,
               max(ano)                                   AS ultima_edicao,
               any_value(d.motivo)                        AS motivo_classificacao
        FROM fato_podio f
        JOIN dim_academia d USING (academia)
        WHERE origem = 'RS'
        GROUP BY f.academia
        ORDER BY ouros DESC, podios DESC, f.academia
    """,
    # Série por academia gaúcha e ano (para gráfico de evolução)
    "academias_rs_por_ano": """
        SELECT academia, ano,
               count(*)                            AS podios,
               count(*) FILTER (WHERE posicao = 1) AS ouros
        FROM fato_podio
        WHERE origem = 'RS'
        GROUP BY academia, ano
        ORDER BY academia, ano
    """,
    # Academias gaúchas no top 10 do ranking oficial de academias de cada edição
    "rs_no_top10": """
        SELECT ano, posicao, academia, pontos
        FROM ranking_academias
        WHERE origem = 'RS'
        ORDER BY ano, posicao, academia
    """,
    # Em que faixas o RS vai melhor
    "rs_por_faixa": """
        SELECT faixa,
               count(*)                                    AS podios,
               count(*) FILTER (WHERE origem = 'RS')       AS podios_rs,
               round(100 * avg((origem = 'RS')::INTEGER), 1) AS pct_rs
        FROM fato_podio
        GROUP BY faixa
        ORDER BY podios DESC, faixa
    """,
}


if __name__ == "__main__":
    PASTA_GOLD.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(VIEWS)

    # conferência: nenhuma academia do pódio pode ficar sem classificação
    [(sem_origem,)] = con.sql("SELECT count(*) FROM fato_podio WHERE origem IS NULL").fetchall()
    if sem_origem:
        raise SystemExit(f"{sem_origem} pódios sem classificação: rode classificar_academias.py")

    for nome, sql in CONSULTAS.items():
        tabela = con.sql(sql).df()
        caminho = PASTA_GOLD / f"{nome}.json"
        tabela.to_json(caminho, orient="records", force_ascii=False, indent=2)
        print(f"{nome}: {len(tabela)} linhas -> {caminho.relative_to(PASTA)}")
