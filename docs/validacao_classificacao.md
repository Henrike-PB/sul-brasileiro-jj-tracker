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
(16 de 18, com 2 "incertas") é otimista. Para medir a regra ajustada com honestidade, era preciso
verificar uma amostra nova, o que foi feito na segunda amostra, abaixo.

## Segunda amostra: a regra ajustada em academias novas

- **Data:** dezembro de 2026, com a regra já ajustada (2+ rankings **e** 10+ medalhas).
- **Amostra:** 25 academias que não estavam na primeira amostra nem nas correções manuais:
  - as 10 seguintes com mais pódios classificadas como **RS** pela presença no circuito gaúcho
    (as classificadas como RS pelo nome da cidade ficaram de fora, porque o nome já diz a cidade);
  - as 10 seguintes com mais pódios classificadas como **fora**;
  - as 5 maiores **incertas**, para ver se a regra deixa academias gaúchas de fora.
- **Verificação:** mesmo método da primeira amostra. A pesquisa na web foi feita por dois agentes
  de IA com busca, sem receber a classificação da regra e com a lista embaralhada. Cada resposta
  tem URL de evidência. As URLs usadas nas correções foram abertas de novo para conferir a cidade.

| Grupo | Verificadas | Acertos | Erros |
|---|---|---|---|
| Regra disse **RS** | 10 | 8 | Schubert Jiu-Jitsu é de Curitiba/PR; Guigo JJ é uma rede nacional com sede em SP e filiais em Porto Alegre, Canoas e Cachoeira do Sul |
| Regra disse **fora** | 10 | 9 | Academia SBA Sylvio Behring é uma rede nacional com escolas em Porto Alegre e no litoral gaúcho |
| **Total** | **20** | **17 (85%)** | 3 |
| Regra disse **incerta** | 5 | — | nenhuma é do RS: Barbosa (SP), Soul Fighters (sede nos EUA), Arena JJ (Curitiba/PR), LEAD BJJ (afiliada de Maringá/PR) e CJJ Team (São José/SC) |

As RS confirmadas foram Garra Team (Serra Gaúcha), Equipe Behring (Porto Alegre), Luciano Pinto
e Virtue (Montenegro), Kulmann (Gravataí), ACBJJ (Bento Gonçalves), Haubert Team (Estrela) e
Barden BJJ (Sapucaia do Sul).

O que a amostra mostra:

- **Fora da amostra de ajuste, a regra acertou 85%**, contra 78% da regra original na primeira
  amostra.
- **Dois dos três erros são redes que não estavam na lista.** A lista de redes é escrita à mão,
  então toda rede nova é um erro em potencial até alguém notar.
- **Um erro é um visitante frequente.** A Schubert, de Curitiba, tem 26 medalhas em 3 rankings
  gaúchos: passa no critério de presença forte. Nenhum corte de medalhas separa esse caso das
  academias gaúchas pequenas (Haubert tem 24, Virtue tem 22), então ele só sai com correção manual.
- **As incertas não escondem academias gaúchas.** Nas 5 maiores, nenhuma era do RS.

**Confiança:** a maioria das respostas tem confiança média. Várias cidades vêm de uma única fonte,
o diretório bjj.space, e em alguns casos há academias com o mesmo nome em outros estados (Garra,
Arena, CJJ, Barbosa). Um dos agentes consultou os rankings do circuito gaúcho, que são dados
brutos do projeto, para desfazer ambiguidades de nome. Ele não teve acesso à classificação.

### Ajustes depois da segunda amostra

1. **Guigo** e **Sylvio Behring** entraram na lista de redes. A Equipe Behring, de Porto Alegre,
   continua RS, porque o termo da rede é o nome completo "sylvio behring".
2. **Schubert** e as 5 incertas verificadas entraram em
   [`config/correcoes_academias.csv`](../config/correcoes_academias.csv) como **fora**, cada uma
   com a sua fonte.

Efeito nos números: as academias gaúchas foram de 41 para **38**, os pódios do RS de 673 para
**639** (de 8,3% para **7,9%**), os ouros de 235 para **224**, e as redes de 44,2% para **45,0%**
dos pódios. A conclusão principal não muda: o RS caiu depois de 2016 e voltou a 8,0% em 2026.

## Casos sem conclusão

- **Michel Maia Jiu-Jitsu** (174 pódios): há indícios de São Leopoldo/RS, mas sem endereço
  próprio confirmado. Por isso foi marcada como "incerta" por correção manual.
- **Au Jiu-Jitsu Team** (66 pódios): não encontrada. A regra mantém "fora", porque a academia
  nunca aparece no circuito gaúcho.

## Limitações conhecidas

- **"RS" significa "compete com frequência no circuito gaúcho"**, não o endereço da academia.
- **Redes nacionais** (Gracie Barra, Alliance, CheckMat etc.) somam cerca de 45% dos pódios e
  não são separadas por estado: o resultado do Sul-Brasileiro não diz de qual filial é o atleta.
- **Nomes diferentes entre as fontes** são comparados por uma chave normalizada (sem acento, sem
  espaço, sem palavras como "JJ" ou "Team"). Variações maiores ("Michel Maia" e "Alex Tchaka e
  Michel Maia") não são unidas automaticamente.
- A cobertura do circuito gaúcho começa em 2019. Uma academia gaúcha que parou antes disso pode
  aparecer como "fora".
- **Visitantes frequentes** de outros estados, com muitas medalhas no circuito gaúcho, passam no
  critério de presença forte. Só a verificação manual pega esses casos.
- **A lista de redes é manual.** Uma rede nova que ainda não está na lista é classificada como se
  fosse academia independente.
