# Validação da classificação de academias

O Sul-Brasileiro informa o nome da academia de cada atleta, mas não o estado. Para saber quais
academias são do RS, o projeto cruza esses nomes com os rankings anuais de equipes de três
organizações gaúchas no SouCompetidor (FJJ-RS 2019–2026, Pro RS 2025–2026 e Copa Sul - RS).
A regra completa está no topo de [`classificar_academias.py`](../classificar_academias.py).

## Como a amostra foi feita

- **Data:** dezembro de 2026.
- **Amostra:** as 10 academias com mais pódios que a regra classificou como **RS** e as 10 com
  mais pódios que a regra classificou como **fora** (nunca aparecem no circuito gaúcho). As duas
  academias já confirmadas por conhecimento direto (Sul Jiu-Jitsu e Kapincho) ficaram de fora.
- **Verificação:** pesquisa na web, sem acesso ao resultado da regra, buscando cidade e UF de
  cada academia em site oficial, Instagram, cadastros de federações e matérias. Cada resposta
  tem URL de evidência e um nível de confiança.

## Resultado com a regra original (2+ rankings gaúchos = RS)

| Grupo | Verificáveis | Acertos | Erros |
|---|---|---|---|
| Regra disse **RS** | 10 | 6 | 2 eram de SC (Ataque Duplo, Start Doing) e 2 eram redes com filial em Porto Alegre (DreamArt, De La Riva) |
| Regra disse **fora** | 8 (2 sem evidência suficiente) | 8 | nenhum |
| **Total** | **18** | **14 (78%)** | 4 |

Os dois erros de SC tinham o mesmo padrão: muitos pódios no Sul-Brasileiro (106 e 67), mas
quase nenhuma medalha no circuito gaúcho (4 e 3). As academias gaúchas verificadas tinham de
15 a 1.895 medalhas. Ou seja, as de SC eram visitantes eventuais.

## Ajuste feito

1. A regra passou a exigir **presença forte** no circuito gaúcho: 2 ou mais rankings **e** 10 ou
   mais medalhas. Quem aparece pouco vira **incerta**, não RS.
2. DreamArt e De La Riva entraram na lista de **redes**.
3. Os casos verificados que a regra não resolve sozinha foram para
   [`config/correcoes_academias.csv`](../config/correcoes_academias.csv), cada um com a sua fonte.

Com o ajuste, nenhuma academia da amostra fica classificada como RS sem ser do RS. As duas de SC
passam a "incerta" pela regra e a "fora" pela correção manual.

**Ressalva:** o ajuste foi motivado por esta mesma amostra, então a taxa de acerto depois dele
(16 de 18, com 2 "incertas") é otimista. Para medir a regra ajustada com honestidade, o ideal é
verificar uma amostra nova.

## Casos sem conclusão

- **Michel Maia Jiu-Jitsu** (174 pódios): há indícios de São Leopoldo/RS, mas sem endereço
  próprio confirmado. Por isso foi marcada como "incerta" por correção manual.
- **Au Jiu-Jitsu Team** (66 pódios): não encontrada. A regra mantém "fora", porque a academia
  nunca aparece no circuito gaúcho.

## Limitações conhecidas

- **"RS" significa "compete com frequência no circuito gaúcho"**, não o endereço da academia.
- **Redes nacionais** (Gracie Barra, Alliance, CheckMat etc.) somam cerca de 44% dos pódios e
  não são separadas por estado: o resultado do Sul-Brasileiro não diz de qual filial é o atleta.
- **Nomes diferentes entre as fontes** são comparados por uma chave normalizada (sem acento, sem
  espaço, sem palavras como "JJ" ou "Team"). Variações maiores ("Michel Maia" e "Alex Tchaka e
  Michel Maia") não são unidas automaticamente.
- A cobertura do circuito gaúcho começa em 2019. Uma academia gaúcha que parou antes disso pode
  aparecer como "fora".
