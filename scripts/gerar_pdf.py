"""
Gera o PDF da chave (Interpretando_o_Brasil.pdf) a partir dos MESMOS dados do site (dados/chave.js), em vez de
usar o PDF exportado dos slides. Assim o PDF fica igual à página: classes e descrições da legenda Coleção 11,
correções de texto, limitação de interpretação, logo LAPIG/UFG.

Estrutura (a numeração é a mesma calculada em gerar_dados.py, usada nos links "ver no PDF" do site):
  1 capa · 2 apresentação, como ler, como citar e sumário · para cada bioma: abertura com a lista de fichas ·
  para cada ficha: uma página por exemplo, com a descrição, imagens, atributos, observações e limitação.

O HTML é montado aqui e impresso pelo Microsoft Edge em modo headless (A4 paisagem).

Uso: python scripts/gerar_dados.py && python scripts/gerar_pdf.py
"""
import html
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "Interpretando_o_Brasil.pdf"
TEMP = RAIZ / "_pdf.html"
SITE = "https://lapig-ufg.github.io/interpretando-o-brasil/"
EDGE = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]
ROTULOS = {"landsat_seco": "Landsat – seco", "landsat_chuvoso": "Landsat – chuvoso",
           "sentinel_seco": "Sentinel-2 – seco", "sentinel_chuvoso": "Sentinel-2 – chuvoso",
           "google_earth": "Google Earth"}

CSS = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: Inter, "Segoe UI", Arial, sans-serif; color: #1b1f1d; font-size: 9.5pt; line-height: 1.4;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; }
h1, h2, h3, .titulo { font-family: Poppins, Inter, "Segoe UI", Arial, sans-serif; }
.pag { width: 297mm; height: 210mm; padding: 11mm 13mm 13mm; position: relative; overflow: hidden;
  page-break-after: always; break-after: page; }
.pag:last-child { page-break-after: auto; break-after: auto; }
.rodape { position: absolute; left: 13mm; right: 13mm; bottom: 6mm; display: flex; justify-content: space-between;
  font-size: 7.5pt; color: #5b6560; border-top: 0.3mm solid #dde2de; padding-top: 1.5mm; }
.rodape a { color: inherit; text-decoration: none; }
a { color: #2f8f6f; }
/* capa */
.capa { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;
  padding: 20mm 30mm; }
.capa img.logo { width: 95mm; margin-bottom: 14mm; }
.capa h1 { font-size: 40pt; margin: 0 0 3mm; color: #1b1f1d; letter-spacing: -0.5pt; }
.capa .sub { font-size: 16pt; margin: 0 0 10mm; color: #2f8f6f; font-weight: 600; }
.capa .faixa { display: flex; gap: 0; width: 120mm; height: 3mm; margin: 0 auto 10mm; border-radius: 2mm; overflow: hidden; }
.capa .faixa span { flex: 1; }
.capa .autores { font-size: 12pt; font-weight: 600; margin: 0 0 7mm; color: #1b1f1d; }
.capa .info { font-size: 10.5pt; color: #5b6560; line-height: 1.6; }
.capa .lab { font-weight: 600; color: #1b1f1d; }
/* apresentação */
.apres { display: grid; grid-template-columns: 1.25fr 1fr; gap: 9mm; }
.apres h2 { font-size: 15pt; margin: 0 0 3mm; }
.apres h3 { font-size: 10.5pt; margin: 5mm 0 1.5mm; color: #2f8f6f; }
.apres p { margin: 0 0 2mm; text-align: justify; }
.apres ul { margin: 0; padding-left: 4.5mm; }
.apres li { margin-bottom: 1.2mm; }
.citacao { background: #eef1ee; border-radius: 2mm; padding: 3mm 4mm; font-size: 8.8pt; }
.sumario { width: 100%; border-collapse: collapse; font-size: 10pt; }
.sumario td { padding: 1.6mm 0; border-bottom: 0.3mm dotted #c9cfcb; }
.sumario td.n { text-align: right; color: #5b6560; white-space: nowrap; }
.sumario a { color: #1b1f1d; text-decoration: none; }
.bola { display: inline-block; width: 3mm; height: 3mm; border-radius: 50%; margin-right: 2mm; vertical-align: -0.3mm; }
/* abertura do bioma */
.abertura { padding: 0; }
.abertura .topo { height: 46mm; padding: 12mm 13mm; color: #fff; display: flex; flex-direction: column; justify-content: flex-end; }
.abertura .topo small { font-size: 10pt; opacity: .9; letter-spacing: 1pt; text-transform: uppercase; }
.abertura .topo h1 { font-size: 34pt; margin: 0; line-height: 1.1; }
.abertura .lista { padding: 8mm 13mm 0; columns: 3; column-gap: 9mm; }
.abertura .grupo { break-inside: avoid; margin-bottom: 4mm; }
.abertura .grupo h3 { font-size: 9pt; text-transform: uppercase; letter-spacing: .5pt; color: #5b6560; margin: 0 0 1.5mm; }
.abertura .item { display: flex; align-items: baseline; gap: 2mm; padding: 1mm 0; border-bottom: 0.3mm dotted #dde2de; }
.abertura .item a { color: #1b1f1d; text-decoration: none; flex: 1; }
.abertura .item .q { width: 3.2mm; height: 3.2mm; border-radius: 0.8mm; flex: none; align-self: center; }
.abertura .item .n { color: #5b6560; font-size: 8.5pt; white-space: nowrap; }
/* cabeçalho das fichas */
.cab { display: flex; align-items: center; gap: 4mm; margin-bottom: 4mm; }
.cab .cor { width: 9mm; height: 9mm; border-radius: 2mm; flex: none; }
.cab .meta { font-size: 8.5pt; color: #5b6560; display: flex; gap: 2.5mm; align-items: center; }
.cab .tag { color: #fff; border-radius: 10mm; padding: 0.4mm 2.6mm; font-weight: 600; font-size: 8pt; }
.cab h2 { font-size: 19pt; margin: 0.5mm 0 0; line-height: 1.15; }
.cab .ex { margin-left: auto; font-size: 10pt; color: #5b6560; font-weight: 600; white-space: nowrap; }
/* página de descrição */
.desc { display: grid; grid-template-columns: 1fr 1fr; gap: 9mm; }
.desc .lim { border-left: 0.8mm solid #d9a24a; padding-left: 3mm; margin-top: 5mm; }
.desc .lim p, .desc > div:last-child p { font-size: 9.3pt; }
.desc .ref { color: #5b6560; }
.desc .aviso { font-size: 7.5pt !important; color: #5b6560; font-style: italic; }
.desc h3 { font-size: 10.5pt; color: #2f8f6f; margin: 0 0 1.5mm; }
.desc p { margin: 0 0 2mm; text-align: justify; font-size: 10.5pt; line-height: 1.5; }
.desc .fonte { font-size: 8pt; color: #5b6560; }
.desc .exs a { display: block; padding: 1.5mm 0; border-bottom: 0.3mm dotted #dde2de; color: #1b1f1d; text-decoration: none; }
.desc .exs a span { float: right; color: #5b6560; }
/* página de exemplo */
.quadros { display: grid; grid-template-columns: repeat(5, 1fr); gap: 2.5mm; }
.quadros figure, .extras figure { margin: 0; }
.quadros figcaption, .extras figcaption { font-size: 7.5pt; color: #5b6560; margin-bottom: 0.8mm; font-weight: 600; }
.quadros img { width: 100%; aspect-ratio: 1; object-fit: cover; display: block; border-radius: 1mm; }
.quadros .vazio { width: 100%; aspect-ratio: 1; border-radius: 1mm; background: #eef1ee; color: #5b6560;
  display: flex; align-items: center; justify-content: center; font-size: 8pt; }
.extras { display: grid; grid-template-columns: 1fr 52mm; gap: 3mm; margin-top: 2.5mm; }
.extras img { width: 100%; height: 31mm; object-fit: contain; object-position: left center; display: block;
  border: 0.3mm solid #dde2de; border-radius: 1mm; background: #fff; }
.extras .mapa img { object-position: center; }
.textos { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6mm; margin-top: 3mm; font-size: 8.6pt; }
.textos h4 { font-size: 1em; margin: 0 0 0.6mm; color: #2f8f6f; }
.textos p { margin: 0 0 1.5mm; text-align: justify; }
.textos .fonte { font-size: 0.85em; color: #5b6560; }
.textos dl { margin: 2mm 0 0; display: grid; grid-template-columns: auto 1fr; gap: 0.6mm 3mm; }
.textos dt { font-weight: 600; color: #5b6560; }
.textos dd { margin: 0; }
.textos .lim { border-left: 0.8mm solid #d9a24a; padding-left: 2.5mm; }
.textos .aviso { font-size: 0.85em; color: #5b6560; font-style: italic; }
.atrib dl { margin: 0; display: grid; grid-template-columns: auto 1fr; gap: 1mm 3mm; font-size: 8.8pt; }
.atrib dt { font-weight: 600; color: #5b6560; }
.atrib dd { margin: 0; }
.atrib h4 { font-size: 8.8pt; margin: 0 0 0.5mm; color: #5b6560; }
.atrib p { margin: 0 0 1.8mm; font-size: 8.8pt; text-align: justify; }
.atrib .lim { border-left: 0.8mm solid #d9a24a; padding-left: 2.5mm; }
.atrib .aviso { font-size: 7.5pt; color: #5b6560; font-style: italic; }
.pend { color: #a0a8a3; font-style: italic; }
"""


# reduz a fonte dos textos de uma página até caber (mínimo 6,8 pt)
AJUSTE = """<script>
function ajustar() {
  document.querySelectorAll('.pag').forEach(p => {
    const t = p.querySelector('.textos'); if (!t) return;
    let s = 8.6; t.style.fontSize = '';
    while (p.scrollHeight > p.clientHeight + 1 && s > 6.8) { s -= 0.2; t.style.fontSize = s.toFixed(1) + 'pt'; }
  });
}
ajustar();
document.fonts.ready.then(ajustar);
</script>"""


def e(t):
    return html.escape(t or "")


def ler_dados():
    t = (RAIZ / "dados" / "chave.js").read_text(encoding="utf-8")
    return json.loads(t[t.index("{"):t.rstrip().rindex("}") + 1])


def hoje():
    d = date.today()
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def pagina(n, corpo, classe="", rodape=True):
    rod = (f'<div class="rodape"><span><a href="#p2">Interpretando o Brasil</a> · LAPIG/UFG · legenda MapBiomas '
           f'Coleção 11</span><span>{n}</span></div>') if rodape else ""
    return f'<section class="pag {classe}" id="p{n}">{corpo}{rod}</section>'


def obs_exemplo(x):
    """Observações do exemplo (iguais às do site)."""
    if not x["observacoes"]:
        return ""
    return "<h4>Observações</h4>" + "".join(f"<p>{e(s)}</p>" for s in x["observacoes"])


def lim_exemplo(x):
    """Limitação do exemplo (igual à do site)."""
    if not x["limitacao"]:
        return ""
    return ('<div class="lim"><h4>Limitação de interpretação da classe</h4>' + "".join(f"<p>{e(s)}</p>" for s in x["limitacao"])
            + "</div>")


def montar(D):
    biomas, classes, ent = D["biomas"], D["classes"], D["entradas"]
    grupos = D["grupos"]
    paginas = []

    # 1. capa
    faixa = "".join(f'<span style="background:{b["cor"]}"></span>' for b in biomas)
    paginas.append(pagina(1, f'''
      <img class="logo" src="img/logo_lapig_ufg.png" alt="LAPIG – UFG">
      <h1>Interpretando o Brasil</h1>
      <p class="sub">Chave de Interpretação Visual para Imagens de Satélite</p>
      <div class="faixa">{faixa}</div>
      <div class="autores">Ana Paula Matos e Silva, Amanda Rosa Falcão, Ana Paula Carlos Assunção, Poliana Vieira e Guilherme Vaz</div>
      <div class="info"><div class="lab">LABORATÓRIO DE SENSORIAMENTO REMOTO E GEOPROCESSAMENTO – LAPIG/UFG</div>
      Classes de cobertura e uso da terra da legenda MapBiomas Coleção 11 nos seis biomas brasileiros<br>
      Goiânia, {date.today().year} · versão de {hoje()}<br><a href="{SITE}">{SITE}</a></div>''', "capa", False))

    # 2. apresentação + sumário
    n_fichas = {b["id"]: sum(1 for k in ent if k.endswith("|" + b["id"])) for b in biomas}
    sumario = "".join(
        f'<tr><td><span class="bola" style="background:{b["cor"]}"></span><a href="#p{b["pagina"]}">{e(b["nome"])}</a>'
        f'</td><td class="n">{n_fichas[b["id"]]} fichas · p. {b["pagina"]}</td></tr>' for b in biomas)
    citacao = (f'SILVA, Ana Paula Matos e; FALCÃO, Amanda Rosa; ASSUNÇÃO, Ana Paula Carlos; VIEIRA, Poliana; VAZ, Guilherme. <strong>Interpretando o Brasil</strong>: chave de interpretação visual para imagens de '
               f'satélite. Goiânia: Laboratório de Sensoriamento Remoto e Geoprocessamento – LAPIG/UFG, '
               f'{date.today().year}. Disponível em: {SITE}.')
    paginas.append(pagina(2, f'''
      <div class="apres"><div>
        <h2>Apresentação</h2><p>{e(D["apresentacao"])}</p>
        <h3>Como ler cada ficha</h3>
        <ul>
          <li><strong>Imagens:</strong> composições Landsat e Sentinel-2 nos períodos seco (jul–ago) e chuvoso
          (jan–fev), e imagem de alta resolução do Google Earth.</li>
          <li><strong>Falsa-cor (R-G-B):</strong> Landsat B5-B6-B4 (infravermelho próximo, SWIR 1, vermelho), em que a
          vegetação aparece em tons de vermelho; Sentinel-2 B11-B8-B4 (SWIR 1, infravermelho próximo, vermelho), em
          que a vegetação aparece verde.</li>
          <li><strong>Série temporal:</strong> NDVI do Sentinel-2 e precipitação acumulada mensal no ponto.</li>
          <li><strong>Tonalidade e textura:</strong> padrões de interpretação visual do alvo.</li>
          <li><strong>Limitação de interpretação da classe:</strong> o que dificulta a interpretação do alvo e com que
          classes ele pode ser confundido.</li>
          <li><strong>Classes e descrições:</strong> nomes, códigos, cores e descrições por bioma seguem a legenda
          MapBiomas Coleção 11.</li>
        </ul>
        <h3>Como citar</h3><div class="citacao">{citacao}</div>
      </div><div>
        <h2>Sumário</h2><table class="sumario">{sumario}</table>
        <p style="margin-top:5mm;color:#5b6560;font-size:8.5pt">Versão on-line, com busca, filtros por grupo e
        versão em inglês: <a href="{SITE}">{SITE}</a></p>
      </div></div>'''))

    CL = {c["id"]: c for c in classes}
    for b in biomas:
        fichas = [(c, ent[f'{c["id"]}|{b["id"]}']) for c in classes if f'{c["id"]}|{b["id"]}' in ent]
        # abertura do bioma
        lista = ""
        for g in grupos:
            itens = [(c, f) for c, f in fichas if c["grupo"] == g]
            if not itens:
                continue
            lista += f'<div class="grupo"><h3>{e(g)}</h3>' + "".join(
                f'<div class="item"><span class="q" style="background:{c["cor"]}"></span>'
                f'<a href="#p{f["pagina"]}">{e(c["nome"])}</a><span class="n">p. {f["pagina"]}</span></div>'
                for c, f in itens) + "</div>"
        paginas.append(pagina(b["pagina"], f'''
          <div class="topo" style="background:{b["cor"]}"><small>Bioma</small><h1>{e(b["nome"])}</h1></div>
          <div class="lista">{lista}</div>''', "abertura"))

        for c, f in fichas:
            tag = f'<span class="tag" style="background:{b["cor"]}">{e(b["nome"])}</span>'
            meta = f'{tag}<span>{e(c["grupo"])}{" · código " + e(c["codigo"]) if c["codigo"] else ""}</span>'

            def cab(extra=""):
                return (f'<div class="cab"><span class="cor" style="background:{c["cor"]}"></span><div>'
                        f'<div class="meta">{meta}</div><h2>{e(c["nome"])}</h2></div>{extra}</div>')

            fonte = (f"Descrição da legenda MapBiomas {D['legenda']}" if f["fonte"] == "legenda"
                     else f"Classe ou bioma sem descrição na legenda MapBiomas {D['legenda']}")
            desc_html = (f'<h4>Descrição</h4><p>{e(f["descricao"]) or '<span class="pend">não informada</span>'}</p>'
                         f'<p class="fonte">{fonte}</p>')
            if not f["exemplos"]:
                paginas.append(pagina(f["pagina"], cab() + f'<div class="textos"><div>{desc_html}</div></div>'))

            for i, x in enumerate(f["exemplos"]):
                srcs = {im["rotulo"]: im["src"] for im in x["imagens"]}
                quadros = "".join(
                    f'<figure><figcaption>{r}</figcaption>'
                    + (f'<img src="{e(srcs[r])}">' if r in srcs else '<div class="vazio">sem imagem</div>')
                    + "</figure>" for r in ROTULOS.values())
                extras = ""
                if x["grafico"] or x["mapa"]:
                    extras = '<div class="extras">'
                    extras += (f'<figure><figcaption>Série temporal Sentinel-2 — NDVI e precipitação acumulada mensal'
                               f'</figcaption><img src="{e(x["grafico"])}"></figure>' if x["grafico"] else "<div></div>")
                    extras += (f'<figure class="mapa"><figcaption>Localização no bioma</figcaption>'
                               f'<img src="{e(x["mapa"])}"></figure>' if x["mapa"] else "")
                    extras += "</div>"
                val = lambda v: e(v) if v else '<span class="pend">não informado</span>'  # noqa: E731
                coord = (f'<a href="https://www.google.com/maps/@?api=1&map_action=map&center={x["lat"]},{x["lon"]}'
                         f'&zoom=15&basemap=satellite">{x["lat"]}, {x["lon"]}</a>' if x["lat"] is not None
                         else val(x["coords"]))
                n_ex = len(f["exemplos"])
                paginas.append(pagina(x["pagina"], cab(f'<span class="ex">Exemplo {i + 1} de {n_ex}</span>' if n_ex > 1
                                                       else "") + f'''
                  <div class="quadros">{quadros}</div>{extras}
                  <div class="textos">
                    <div>{desc_html}
                      <dl><dt>Coordenadas</dt><dd>{coord}</dd><dt>Falsa-cor</dt><dd>{val(x["falsa_cor"])}</dd>
                      <dt>Tonalidade</dt><dd>{val(x["tonalidade"])}</dd><dt>Textura</dt><dd>{val(x["textura"])}</dd></dl>
                    </div>
                    <div>{obs_exemplo(x)}</div>
                    <div>{lim_exemplo(x)}</div>
                  </div>'''))
    return paginas


def main():
    D = ler_dados()
    paginas = montar(D)
    TEMP.write_text(
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Interpretando o Brasil</title>'
        '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600'
        f'&display=block" rel="stylesheet"><style>{CSS}</style></head><body>' + "".join(paginas) + AJUSTE + "</body></html>",
        encoding="utf-8")
    if "--html" in sys.argv:  # só o HTML, para conferir no navegador
        print(TEMP)
        return
    edge = next((p for p in EDGE if p.exists()), None)
    if not edge:
        sys.exit("Microsoft Edge não encontrado")
    perfil = RAIZ / "_perfil_edge"
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=60000", f"--user-data-dir={perfil}",
                    f"--print-to-pdf={SAIDA}", TEMP.as_uri()], check=True, capture_output=True, timeout=900)
    TEMP.unlink()
    import shutil
    shutil.rmtree(perfil, ignore_errors=True)
    import pymupdf
    n = pymupdf.open(SAIDA).page_count
    print(f"{SAIDA.name}: {n} páginas ({len(paginas)} esperadas), {SAIDA.stat().st_size / 1e6:.1f} MB")
    if n != len(paginas):
        print("AVISO: o número de páginas não bate; algum conteúdo transbordou da página")


if __name__ == "__main__":
    main()
