// Front estático do Sul-Brasileiro JJ Tracker.
// Lê os JSONs de data/ (gerados por analisar.py) e desenha os gráficos em SVG puro.
// Todo texto vindo dos dados entra via textContent, nunca como HTML.

const SVG_NS = "http://www.w3.org/2000/svg";
const ARQUIVOS = ["resumo_por_ano", "academias_rs", "academias_rs_por_ano", "rs_no_top10", "rs_por_faixa"];

const ORDEM_FAIXAS = ["Branca, Cinza, Amarela, Laranja, Verde", "Branca", "Azul", "Roxa", "Marrom", "Preta"];
const NOME_FAIXA = {
  "Branca, Cinza, Amarela, Laranja, Verde": "Infantis",
};

const SERIES_EDICAO = [
  { chave: "rs", classe: "serie-rs", nome: "Academias gaúchas" },
  { chave: "rede", classe: "serie-rede", nome: "Redes nacionais" },
  { chave: "outras", classe: "serie-outras", nome: "Outras academias" },
];

const numero = new Intl.NumberFormat("pt-BR");
const decimal = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const pct = (valor) => `${decimal.format(valor)}%`;

const FONTE = 'system-ui, -apple-system, "Segoe UI", sans-serif';
const GAP = 2; // espaço da superfície entre segmentos e barras vizinhas
const RAIO = 4; // ponta arredondada só na extremidade do dado

const estado = { dados: null, academiaSelecionada: null };

// ---------- utilitários de DOM ----------

function svgEl(tag, attrs = {}, pai = null) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [chave, valor] of Object.entries(attrs)) el.setAttribute(chave, valor);
  if (pai) pai.appendChild(el);
  return el;
}

function texto(pai, conteudo, attrs = {}) {
  const el = svgEl("text", attrs, pai);
  el.textContent = conteudo;
  return el;
}

function htmlEl(tag, conteudo, classe) {
  const el = document.createElement(tag);
  if (conteudo !== undefined && conteudo !== null) el.textContent = conteudo;
  if (classe) el.className = classe;
  return el;
}

const medidor = document.createElement("canvas").getContext("2d");
function larguraTexto(conteudo, tamanho = 12) {
  medidor.font = `${tamanho}px ${FONTE}`;
  return medidor.measureText(conteudo).width;
}

function encurtar(conteudo, larguraMax, tamanho) {
  if (larguraTexto(conteudo, tamanho) <= larguraMax) return conteudo;
  let corte = conteudo;
  while (corte.length > 1 && larguraTexto(`${corte}…`, tamanho) > larguraMax) corte = corte.slice(0, -1);
  return `${corte.trimEnd()}…`;
}

// Coluna com topo arredondado e base reta (ancorada na linha de base).
function caminhoColuna(x, y, largura, altura, arredondar = true) {
  const r = arredondar ? Math.min(RAIO, largura / 2, altura) : 0;
  return [
    `M${x},${y + altura}`,
    `V${y + r}`,
    `Q${x},${y} ${x + r},${y}`,
    `H${x + largura - r}`,
    `Q${x + largura},${y} ${x + largura},${y + r}`,
    `V${y + altura}`,
    "Z",
  ].join("");
}

// Barra horizontal com a ponta direita arredondada.
function caminhoBarra(x, y, largura, altura) {
  const r = Math.min(RAIO, altura / 2, largura);
  return [
    `M${x},${y}`,
    `H${x + largura - r}`,
    `Q${x + largura},${y} ${x + largura},${y + r}`,
    `V${y + altura - r}`,
    `Q${x + largura},${y + altura} ${x + largura - r},${y + altura}`,
    `H${x}`,
    "Z",
  ].join("");
}

function ticksLimpos(maximo, quantidade = 4) {
  const bruto = maximo / quantidade;
  const potencia = 10 ** Math.floor(Math.log10(bruto));
  const passo = [1, 2, 2.5, 5, 10].map((m) => m * potencia).find((p) => p >= bruto);
  const topo = Math.ceil(maximo / passo) * passo;
  const ticks = [];
  for (let v = 0; v <= topo + 1e-9; v += passo) ticks.push(Math.round(v * 100) / 100);
  return ticks;
}

// ---------- tooltip (hover e foco do teclado) ----------

const tooltip = document.getElementById("tooltip");

function mostrarTooltip(titulo, linhas, posicao) {
  tooltip.replaceChildren();
  tooltip.appendChild(htmlEl("div", titulo, "tooltip-titulo"));
  for (const linha of linhas) {
    const div = htmlEl("div", null, "tooltip-linha");
    const rotulo = htmlEl("span");
    if (linha.classe) rotulo.appendChild(htmlEl("span", null, `amostra ${linha.classe}`));
    rotulo.appendChild(document.createTextNode(linha.rotulo));
    div.appendChild(rotulo);
    if (linha.valor !== undefined) div.appendChild(htmlEl("strong", linha.valor));
    tooltip.appendChild(div);
  }
  tooltip.hidden = false;
  posicionarTooltip(posicao);
}

function posicionarTooltip({ x, y }) {
  const margem = 12;
  const { width, height } = tooltip.getBoundingClientRect();
  let esquerda = x + 14;
  let topo = y + 14;
  if (esquerda + width + margem > window.innerWidth) esquerda = x - width - 14;
  if (topo + height + margem > window.innerHeight) topo = y - height - 14;
  tooltip.style.left = `${Math.max(margem, esquerda)}px`;
  tooltip.style.top = `${Math.max(margem, topo)}px`;
}

function esconderTooltip() {
  tooltip.hidden = true;
}

window.addEventListener("scroll", esconderTooltip, { passive: true });
document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") esconderTooltip();
});

// Liga um alvo (retângulo transparente maior que a marca) ao tooltip e ao realce.
function ligarInteracao({ alvo, marca, container, titulo, linhas, rotuloAcessivel, aoAtivar }) {
  alvo.setAttribute("tabindex", "0");
  alvo.setAttribute("role", aoAtivar ? "button" : "img");
  alvo.setAttribute("aria-label", rotuloAcessivel);

  const ativar = () => {
    container.classList.add("com-foco");
    marca.classList.add("ativa");
  };
  const desativar = () => {
    container.classList.remove("com-foco");
    marca.classList.remove("ativa");
    esconderTooltip();
  };

  alvo.addEventListener("pointerenter", (e) => {
    ativar();
    mostrarTooltip(titulo, linhas, { x: e.clientX, y: e.clientY });
  });
  alvo.addEventListener("pointermove", (e) => posicionarTooltip({ x: e.clientX, y: e.clientY }));
  alvo.addEventListener("pointerleave", desativar);
  alvo.addEventListener("focus", () => {
    ativar();
    const caixa = alvo.getBoundingClientRect();
    mostrarTooltip(titulo, linhas, { x: caixa.left + caixa.width / 2, y: caixa.top });
  });
  alvo.addEventListener("blur", desativar);

  if (aoAtivar) {
    alvo.addEventListener("click", aoAtivar);
    alvo.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        aoAtivar();
      }
    });
  }
}

function novoSvg(container, largura, altura, descricao) {
  // redesenhar remove o alvo em foco sem disparar blur: limpa o realce aqui
  container.classList.remove("com-foco");
  esconderTooltip();
  container.replaceChildren();
  const svg = svgEl("svg", {
    viewBox: `0 0 ${largura} ${altura}`,
    width: largura,
    height: altura,
    role: "group",
    "aria-label": descricao,
  });
  container.appendChild(svg);
  return svg;
}

// ---------- tabelas ----------

function preencherTabela(tabela, colunas, linhas) {
  tabela.replaceChildren();
  const thead = document.createElement("thead");
  const trCab = document.createElement("tr");
  for (const coluna of colunas) {
    const th = htmlEl("th", coluna.titulo, coluna.num ? "num" : "");
    th.scope = "col";
    trCab.appendChild(th);
  }
  thead.appendChild(trCab);
  const tbody = document.createElement("tbody");
  for (const linha of linhas) {
    const tr = document.createElement("tr");
    for (const coluna of colunas) tr.appendChild(htmlEl("td", coluna.valor(linha), coluna.num ? "num" : ""));
    tbody.appendChild(tr);
  }
  tabela.append(thead, tbody);
}

// ---------- KPIs ----------

function montarKpis({ resumo, academias }) {
  const total = resumo.reduce((s, r) => s + r.podios, 0);
  const rs = resumo.reduce((s, r) => s + r.podios_rs, 0);
  const ouros = resumo.reduce((s, r) => s + r.ouros_rs, 0);
  const pctRede = resumo.reduce((s, r) => s + r.pct_rede * r.podios, 0) / total;
  const anos = resumo.map((r) => r.ano);

  const kpis = [
    { valor: numero.format(total), rotulo: `pódios em ${resumo.length} edições (${Math.min(...anos)}–${Math.max(...anos)})` },
    { valor: numero.format(rs), rotulo: `pódios de academias gaúchas, ${pct((rs / total) * 100)} do total` },
    { valor: numero.format(ouros), rotulo: "ouros gaúchos" },
    { valor: numero.format(academias.length), rotulo: "academias gaúchas já subiram ao pódio" },
  ];
  const container = document.getElementById("kpis");
  container.replaceChildren();
  for (const kpi of kpis) {
    const div = htmlEl("div", null, "kpi");
    div.append(htmlEl("span", kpi.valor, "kpi-valor"), htmlEl("span", kpi.rotulo, "kpi-rotulo"));
    container.appendChild(div);
  }
  document.getElementById("pct-rede-geral").textContent = `Cerca de ${Math.round(pctRede)}%`;
}

// ---------- gráfico 1: composição dos pódios por edição (colunas 100% empilhadas) ----------

function graficoEdicoes(container, resumo) {
  const largura = container.clientWidth;
  const altura = largura < 560 ? 260 : 300;
  const m = { topo: 10, direita: 4, baixo: 26, esquerda: 40 };
  const larguraUtil = largura - m.esquerda - m.direita;
  const alturaUtil = altura - m.topo - m.baixo;
  const banda = larguraUtil / resumo.length;
  const larguraColuna = Math.min(24, banda * 0.62);
  const y = (v) => m.topo + alturaUtil * (1 - v / 100);

  const svg = novoSvg(container, largura, altura, "Colunas empilhadas: participação de academias gaúchas, redes nacionais e outras academias nos pódios de cada edição");

  for (const tick of [0, 25, 50, 75, 100]) {
    const yt = y(tick);
    if (tick > 0) svgEl("line", { x1: m.esquerda, x2: largura - m.direita, y1: yt, y2: yt, class: "grade" }, svg);
    texto(svg, `${tick}%`, { x: m.esquerda - 8, y: yt + 4, "text-anchor": "end" });
  }

  const curto = banda < 40;
  resumo.forEach((r, i) => {
    const valores = { rs: r.pct_rs, rede: r.pct_rede, outras: Math.max(0, 100 - r.pct_rs - r.pct_rede) };
    const cx = m.esquerda + banda * i + banda / 2;
    const x0 = cx - larguraColuna / 2;
    const grupo = svgEl("g", { class: "marca" }, svg);

    let acumulado = 0;
    SERIES_EDICAO.forEach((serie, j) => {
      const inicio = acumulado;
      acumulado += valores[serie.chave];
      const base = y(inicio) - (j > 0 ? GAP / 2 : 0);
      const topo = y(acumulado) + (j < SERIES_EDICAO.length - 1 ? GAP / 2 : 0);
      const h = base - topo;
      if (h <= 0) return;
      const ultimo = j === SERIES_EDICAO.length - 1;
      svgEl("path", { d: caminhoColuna(x0, topo, larguraColuna, h, ultimo), class: serie.classe }, grupo);
    });

    texto(svg, curto ? `’${String(r.ano).slice(2)}` : String(r.ano), {
      x: cx,
      y: altura - 8,
      "text-anchor": "middle",
    });

    const outras = valores.outras;
    const alvo = svgEl("rect", { x: cx - banda / 2, y: m.topo, width: banda, height: alturaUtil, class: "alvo" }, svg);
    ligarInteracao({
      alvo,
      marca: grupo,
      container,
      titulo: `${r.ano} · ${numero.format(r.podios)} pódios`,
      linhas: [
        { classe: "serie-rs", rotulo: `Academias gaúchas (${numero.format(r.podios_rs)})`, valor: pct(r.pct_rs) },
        { classe: "serie-rede", rotulo: "Redes nacionais", valor: pct(r.pct_rede) },
        { classe: "serie-outras", rotulo: "Outras academias", valor: pct(outras) },
      ],
      rotuloAcessivel: `${r.ano}: academias gaúchas ${pct(r.pct_rs)} (${r.podios_rs} pódios), redes nacionais ${pct(r.pct_rede)}, outras ${pct(outras)}, de ${r.podios} pódios`,
    });
  });

  svgEl("line", { x1: m.esquerda, x2: largura - m.direita, y1: y(0), y2: y(0), class: "linha-base" }, svg);
}

function textosEdicoes(resumo) {
  const pico = resumo.reduce((a, b) => (b.pct_rs > a.pct_rs ? b : a));
  const vale = resumo.reduce((a, b) => (b.pct_rs < a.pct_rs ? b : a));
  const primeiro = resumo[0];
  const ultimo = resumo[resumo.length - 1];
  document.getElementById("sub-edicoes").textContent =
    `As academias gaúchas tinham ${pct(primeiro.pct_rs)} dos pódios em ${primeiro.ano}, chegaram a ${pct(pico.pct_rs)} em ${pico.ano}, ` +
    `caíram para ${pct(vale.pct_rs)} em ${vale.ano} e fecharam ${ultimo.ano} com ${pct(ultimo.pct_rs)}. ` +
    `No mesmo período, as redes nacionais foram de ${pct(primeiro.pct_rede)} para ${pct(ultimo.pct_rede)}.`;

  preencherTabela(
    document.getElementById("tabela-edicoes"),
    [
      { titulo: "Edição", valor: (r) => r.ano },
      { titulo: "Pódios", valor: (r) => numero.format(r.podios), num: true },
      { titulo: "Pódios gaúchos", valor: (r) => numero.format(r.podios_rs), num: true },
      { titulo: "Ouros gaúchos", valor: (r) => numero.format(r.ouros_rs), num: true },
      { titulo: "% gaúchas", valor: (r) => pct(r.pct_rs), num: true },
      { titulo: "% redes", valor: (r) => pct(r.pct_rede), num: true },
      { titulo: "% outras", valor: (r) => pct(Math.max(0, 100 - r.pct_rs - r.pct_rede)), num: true },
    ],
    resumo,
  );
}

// ---------- barras horizontais com rótulo na ponta (academias e faixas) ----------

function barrasHorizontais(container, itens, { descricao, formatarValor, referencia, aoAtivar, selecionado }) {
  const largura = container.clientWidth;
  const alturaLinha = 30;
  const espessura = 18;
  const tamanhoRotulo = 13;
  const topoExtra = referencia ? 22 : 4;
  const altura = topoExtra + itens.length * alturaLinha + 4;

  const larguraValor = Math.max(...itens.map((d) => larguraTexto(formatarValor(d.valor), 12))) + 10;
  const larguraNomes = Math.max(...itens.map((d) => larguraTexto(d.nome, tamanhoRotulo)));
  const esquerda = Math.min(larguraNomes, largura * 0.42) + 12;
  const larguraUtil = largura - esquerda - larguraValor;
  const maximo = Math.max(...itens.map((d) => d.valor), referencia ? referencia.valor : 0);
  const x = (v) => esquerda + (larguraUtil * v) / maximo;

  const svg = novoSvg(container, largura, altura, descricao);

  if (referencia) {
    const xr = x(referencia.valor);
    svgEl("line", { x1: xr, x2: xr, y1: topoExtra - 6, y2: altura - 2, class: "grade" }, svg);
    texto(svg, referencia.rotulo, { x: xr, y: topoExtra - 10, "text-anchor": "middle" });
  }

  itens.forEach((d, i) => {
    const yLinha = topoExtra + i * alturaLinha;
    const yBarra = yLinha + (alturaLinha - espessura) / 2;
    const grupo = svgEl("g", { class: d.nome === selecionado ? "marca selecionada" : "marca" }, svg);
    const comprimento = Math.max(1, x(d.valor) - esquerda);
    svgEl("path", { d: caminhoBarra(esquerda, yBarra, comprimento, espessura), class: "serie-rs" }, grupo);
    texto(grupo, encurtar(d.nome, esquerda - 12, tamanhoRotulo), {
      x: esquerda - 10,
      y: yLinha + alturaLinha / 2 + 4.5,
      "text-anchor": "end",
      class: "rotulo-linha rotulo-forte",
    });
    texto(grupo, formatarValor(d.valor), { x: esquerda + comprimento + 6, y: yLinha + alturaLinha / 2 + 4 });

    const alvo = svgEl("rect", { x: 0, y: yLinha, width: largura, height: alturaLinha, class: "alvo" }, svg);
    ligarInteracao({
      alvo,
      marca: grupo,
      container,
      titulo: d.nome,
      linhas: d.linhas,
      rotuloAcessivel: d.rotuloAcessivel,
      aoAtivar: aoAtivar ? () => aoAtivar(d) : null,
    });
  });

  svgEl("line", { x1: esquerda, x2: esquerda, y1: topoExtra - 2, y2: altura - 2, class: "linha-base" }, svg);
}

function graficoAcademias(container, academias) {
  const itens = academias.slice(0, 15).map((a) => ({
    nome: a.academia,
    valor: a.podios,
    linhas: [
      { rotulo: "Ouros", valor: numero.format(a.ouros) },
      { rotulo: "Pratas", valor: numero.format(a.pratas) },
      { rotulo: "Bronzes", valor: numero.format(a.bronzes) },
      { rotulo: "Pódios na faixa preta", valor: numero.format(a.podios_faixa_preta) },
      { rotulo: `${a.edicoes} edições, de ${a.primeira_edicao} a ${a.ultima_edicao}` },
    ],
    rotuloAcessivel: `${a.academia}: ${a.podios} pódios, sendo ${a.ouros} ouros. Ver edição a edição.`,
  }));
  barrasHorizontais(container, itens, {
    descricao: "Barras: as 15 academias gaúchas com mais pódios no Sul-Brasileiro",
    formatarValor: (v) => numero.format(v),
    selecionado: estado.academiaSelecionada,
    aoAtivar: (d) => {
      selecionarAcademia(d.nome);
      const destino = document.getElementById("titulo-academia-ano");
      const suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      destino.scrollIntoView({ behavior: suave ? "smooth" : "auto", block: "start" });
      document.getElementById("escolha-academia").focus({ preventScroll: true });
    },
  });
}

function tabelaAcademias(academias) {
  preencherTabela(
    document.getElementById("tabela-academias"),
    [
      { titulo: "#", valor: (a) => academias.indexOf(a) + 1, num: true },
      { titulo: "Academia", valor: (a) => a.academia },
      { titulo: "Pódios", valor: (a) => numero.format(a.podios), num: true },
      { titulo: "Ouros", valor: (a) => numero.format(a.ouros), num: true },
      { titulo: "Pratas", valor: (a) => numero.format(a.pratas), num: true },
      { titulo: "Bronzes", valor: (a) => numero.format(a.bronzes), num: true },
      { titulo: "Faixa preta", valor: (a) => numero.format(a.podios_faixa_preta), num: true },
      { titulo: "Edições", valor: (a) => a.edicoes, num: true },
      { titulo: "Período", valor: (a) => (a.primeira_edicao === a.ultima_edicao ? a.primeira_edicao : `${a.primeira_edicao}–${a.ultima_edicao}`) },
    ],
    academias,
  );
}

function graficoFaixas(container, faixas, resumo) {
  const total = resumo.reduce((s, r) => s + r.podios, 0);
  const rs = resumo.reduce((s, r) => s + r.podios_rs, 0);
  const media = (rs / total) * 100;
  const porNome = Object.fromEntries(faixas.map((f) => [f.faixa, f]));
  const ordenadas = ORDEM_FAIXAS.filter((nome) => porNome[nome]).map((nome) => porNome[nome]);

  const itens = ordenadas.map((f) => {
    const nome = NOME_FAIXA[f.faixa] || f.faixa;
    const linhas = [
      { rotulo: "Pódios na faixa", valor: numero.format(f.podios) },
      { rotulo: "Pódios gaúchos", valor: numero.format(f.podios_rs) },
    ];
    if (NOME_FAIXA[f.faixa]) linhas.push({ rotulo: "Faixas branca a verde, amostra pequena" });
    return {
      nome,
      valor: f.pct_rs,
      linhas,
      rotuloAcessivel: `${nome}: ${pct(f.pct_rs)} dos pódios com academias gaúchas (${f.podios_rs} de ${f.podios})`,
    };
  });

  barrasHorizontais(container, itens, {
    descricao: "Barras: percentual dos pódios de cada faixa que ficou com academias gaúchas",
    formatarValor: pct,
    referencia: { valor: media, rotulo: `média geral ${pct(media)}` },
  });

  preencherTabela(
    document.getElementById("tabela-faixas"),
    [
      { titulo: "Faixa", valor: (f) => NOME_FAIXA[f.faixa] || f.faixa },
      { titulo: "Pódios", valor: (f) => numero.format(f.podios), num: true },
      { titulo: "Pódios gaúchos", valor: (f) => numero.format(f.podios_rs), num: true },
      { titulo: "% gaúchas", valor: (f) => pct(f.pct_rs), num: true },
    ],
    ordenadas,
  );
}

// ---------- gráfico: uma academia, edição a edição (colunas com valor no topo) ----------

function serieDaAcademia(nome) {
  const { resumo, porAno } = estado.dados;
  const linhas = porAno.filter((r) => r.academia === nome);
  const porEdicao = Object.fromEntries(linhas.map((r) => [r.ano, r]));
  return resumo.map((r) => ({
    ano: r.ano,
    podios: porEdicao[r.ano] ? porEdicao[r.ano].podios : 0,
    ouros: porEdicao[r.ano] ? porEdicao[r.ano].ouros : 0,
  }));
}

function graficoAcademiaAno(container, nome) {
  const serie = serieDaAcademia(nome);
  const largura = container.clientWidth;
  const altura = largura < 560 ? 200 : 220;
  const m = { topo: 22, direita: 4, baixo: 26, esquerda: 4 };
  const larguraUtil = largura - m.esquerda - m.direita;
  const alturaUtil = altura - m.topo - m.baixo;
  const banda = larguraUtil / serie.length;
  const larguraColuna = Math.min(24, banda * 0.62);
  const maximo = Math.max(1, ...serie.map((s) => s.podios));
  const y = (v) => m.topo + alturaUtil * (1 - v / maximo);

  const svg = novoSvg(container, largura, altura, `Colunas: pódios de ${nome} em cada edição do Sul-Brasileiro`);
  const curto = banda < 40;

  serie.forEach((s, i) => {
    const cx = m.esquerda + banda * i + banda / 2;
    const grupo = svgEl("g", { class: "marca" }, svg);
    if (s.podios > 0) {
      const topo = y(s.podios);
      svgEl("path", { d: caminhoColuna(cx - larguraColuna / 2, topo, larguraColuna, y(0) - topo), class: "serie-rs" }, grupo);
    }
    texto(grupo, numero.format(s.podios), {
      x: cx,
      y: y(s.podios) - 6,
      "text-anchor": "middle",
      class: s.podios > 0 ? "rotulo-forte" : "",
    });
    texto(svg, curto ? `’${String(s.ano).slice(2)}` : String(s.ano), { x: cx, y: altura - 8, "text-anchor": "middle" });

    const alvo = svgEl("rect", { x: cx - banda / 2, y: m.topo - 18, width: banda, height: alturaUtil + 18, class: "alvo" }, svg);
    const linhas = s.podios
      ? [
          { rotulo: "Pódios", valor: numero.format(s.podios) },
          { rotulo: "Ouros", valor: numero.format(s.ouros) },
        ]
      : [{ rotulo: "Nenhum pódio nesta edição" }];
    ligarInteracao({
      alvo,
      marca: grupo,
      container,
      titulo: `${nome} · ${s.ano}`,
      linhas,
      rotuloAcessivel: `${s.ano}: ${s.podios} pódios, ${s.ouros} ouros`,
    });
  });

  svgEl("line", { x1: m.esquerda, x2: largura - m.direita, y1: y(0), y2: y(0), class: "linha-base" }, svg);

  const academia = estado.dados.academias.find((a) => a.academia === nome);
  document.getElementById("sub-academia-ano").textContent =
    `${numero.format(academia.podios)} pódios (${numero.format(academia.ouros)} ouros) em ${academia.edicoes} ` +
    `${academia.edicoes === 1 ? "edição" : "edições"}. Pódios por edição do Sul-Brasileiro.`;

  preencherTabela(
    document.getElementById("tabela-academia-ano"),
    [
      { titulo: "Edição", valor: (s) => s.ano },
      { titulo: "Pódios", valor: (s) => numero.format(s.podios), num: true },
      { titulo: "Ouros", valor: (s) => numero.format(s.ouros), num: true },
    ],
    serie,
  );
}

function selecionarAcademia(nome) {
  estado.academiaSelecionada = nome;
  document.getElementById("escolha-academia").value = nome;
  desenharTudo();
}

function montarSelect(academias) {
  const select = document.getElementById("escolha-academia");
  select.replaceChildren();
  for (const a of academias) {
    const opcao = htmlEl("option", `${a.academia} (${a.podios})`);
    opcao.value = a.academia;
    select.appendChild(opcao);
  }
  select.value = estado.academiaSelecionada;
  select.addEventListener("change", () => selecionarAcademia(select.value));
}

// ---------- tabela do top 10 ----------

function tabelaTop10(top10) {
  preencherTabela(
    document.getElementById("tabela-top10"),
    [
      { titulo: "Edição", valor: (r) => r.ano },
      { titulo: "Posição", valor: (r) => `${r.posicao}º`, num: true },
      { titulo: "Academia", valor: (r) => r.academia },
      { titulo: "Pontos", valor: (r) => numero.format(r.pontos), num: true },
    ],
    top10,
  );
}

// ---------- tema ----------

function montarAlternadorTema() {
  const botao = document.getElementById("alternar-tema");
  const rotulo = document.getElementById("rotulo-tema");
  const escuroSistema = window.matchMedia("(prefers-color-scheme: dark)");
  const temaAtual = () => document.documentElement.dataset.theme || (escuroSistema.matches ? "dark" : "light");
  const atualizar = () => {
    rotulo.textContent = temaAtual() === "dark" ? "Escuro" : "Claro";
  };
  botao.addEventListener("click", () => {
    const novo = temaAtual() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = novo;
    try {
      localStorage.setItem("tema", novo);
    } catch (e) {
      // sem localStorage, o tema só vale até recarregar
    }
    atualizar();
  });
  escuroSistema.addEventListener("change", atualizar);
  atualizar();
}

// ---------- montagem ----------

function desenharTudo() {
  const { resumo, academias, faixas } = estado.dados;
  graficoEdicoes(document.getElementById("grafico-edicoes"), resumo);
  graficoAcademias(document.getElementById("grafico-academias"), academias);
  graficoAcademiaAno(document.getElementById("grafico-academia-ano"), estado.academiaSelecionada);
  graficoFaixas(document.getElementById("grafico-faixas"), faixas, resumo);
}

async function carregar() {
  const respostas = await Promise.all(
    ARQUIVOS.map(async (nome) => {
      const resposta = await fetch(`data/${nome}.json`);
      if (!resposta.ok) throw new Error(`não consegui carregar data/${nome}.json (${resposta.status})`);
      return resposta.json();
    }),
  );
  const [resumo, academias, porAno, top10, faixas] = respostas;
  resumo.sort((a, b) => a.ano - b.ano);
  academias.sort((a, b) => b.podios - a.podios || b.ouros - a.ouros);
  return { resumo, academias, porAno, top10, faixas };
}

async function iniciar() {
  montarAlternadorTema();
  try {
    estado.dados = await carregar();
  } catch (erro) {
    const aviso = htmlEl("p", `Erro: ${erro.message}.`, "nota");
    document.querySelector("main").prepend(aviso);
    return;
  }
  const { resumo, academias, top10 } = estado.dados;
  estado.academiaSelecionada = academias[0].academia;

  montarKpis(estado.dados);
  for (const el of document.querySelectorAll("[data-n-academias]")) el.textContent = numero.format(academias.length);
  textosEdicoes(resumo);
  tabelaAcademias(academias);
  tabelaTop10(top10);
  montarSelect(academias);
  desenharTudo();

  let pendente = null;
  let larguraAnterior = document.querySelector("main").clientWidth;
  new ResizeObserver(() => {
    const larguraAtual = document.querySelector("main").clientWidth;
    if (larguraAtual === larguraAnterior) return;
    larguraAnterior = larguraAtual;
    cancelAnimationFrame(pendente);
    pendente = requestAnimationFrame(desenharTudo);
  }).observe(document.querySelector("main"));
}

iniciar();
