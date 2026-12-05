"""
Importa da apresentação "Interpretando o brasil: pastagem" (PDF exportado do Google Slides) SÓ os exemplos de
PASTAGEM CULTIVADA e os acrescenta às fichas de Pastagem do site (depois dos exemplos da chave principal).

Gera:
  dados/exemplos_pastagem.csv           mesmas colunas de dados/exemplos.csv (+ "fonte")
  img/pastagem_cultivada/<bioma>/*.jpg  recortes das imagens (fora de img/<bioma>/, que o importar_pdf.py apaga)

As observações dos slides de pastagem NÃO entram (pedido de 05/12/2026): o exemplo fica com a observação
da ficha de Pastagem. Ficam de fora: exemplos repetidos (mesma coordenada), pontos fora do bioma da aba e as páginas em PULAR.

Uso: python scripts/importar_pastagem.py "C:/caminho/Interpretando o brasil_ pastagem.pdf"
     (depois: correcoes_automaticas.py, gerar_limitacoes.py, gerar_dados.py, gerar_pdf.py)
"""
import csv
import io
import json
import re
import shutil
import sys
from pathlib import Path

import pymupdf as fitz
from PIL import Image
from shapely.geometry import Point, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importar_pdf import (BIOMAS, COMPOSTA, GRAFICO, MAPA, PX_GRAFICO, PX_MAPA, PX_QUADROS, QUADROS,  # noqa: E402
                          ROTULOS_EX, campos, ler_pagina, recorte, salvar, sem_acento, vazio)

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
PASTA = RAIZ / "img" / "pastagem_cultivada"
# páginas do PDF de pastagem retiradas: p. 92 (Pampa), marcada "CONFIRMAR" nos slides; fica fora por enquanto
# (pedido de 05/12/2026)
PULAR = {92: "Pampa, fora por enquanto"}
LIXO = re.compile(r"\b\d{4}:\s*-?\d+\.\d+,\s*-?\d+\.\d+")  # "6977: -3.6733, -65.3024" solto nos slides


def coords(txt):
    nums = re.findall(r"-?\d+(?:\.\d+)?", txt)
    return (float(nums[0]), float(nums[1])) if len(nums) >= 2 else (None, None)


def main(pdf):
    doc = fitz.open(pdf)
    por_lado = {b[3]: b[0] for b in BIOMAS}
    g = json.load(open(DADOS / "contornos_biomas.geojson", encoding="utf-8"))
    nome_id = {b[1]: b[0] for b in BIOMAS}
    polys = {nome_id[f["properties"]["bioma"]]: shape(f["geometry"]) for f in g["features"]}
    if PASTA.exists():
        shutil.rmtree(PASTA)
    linhas, vistos, cont, avisos = [], set(), {}, []
    for i, p in enumerate(doc):
        n = i + 1
        lado, titulo, corpo = ler_pagina(p)
        t = sem_acento(titulo).lower()
        if "Coords" not in corpo or "pastagem" not in t or "cultivad" not in t:
            continue
        bioma = por_lado.get(sem_acento(lado).upper().replace(" ", ""))
        c = campos(LIXO.sub(" ", corpo), ROTULOS_EX)
        lat, lon = coords(c["Coords"])
        if n in PULAR:
            avisos.append(f"p{n}: retirada ({PULAR[n]})")
            continue
        if lat is None or not bioma:
            avisos.append(f"p{n}: sem coordenada ou bioma")
            continue
        if (round(lat, 4), round(lon, 4)) in vistos:
            avisos.append(f"p{n}: repetida ({lat}, {lon})")
            continue
        if not polys[bioma].contains(Point(lon, lat)):
            avisos.append(f"p{n}: ponto ({lat}, {lon}) fora do bioma {bioma}")
            continue
        vistos.add((round(lat, 4), round(lon, 4)))
        cont[bioma] = cont.get(bioma, 0) + 1
        base = PASTA / bioma / f"cult{cont[bioma]}"
        linha = {"bioma": bioma, "classe": "Pastagem", "ordem": 100 + cont[bioma], "pagina": f"pastagem-{n}",
                 "coords": f"{lat}, {lon}", "falsa_cor": c["Falsa-Cor"], "tonalidade": c["Tonalidade"],
                 "textura": c["Textura"], "observacoes": "", "origem": "", "fonte": "pastagem"}
        # captura de tela única da ferramenta (2048 px de largura): 2048 x 984/981 = layout padrão; 2048 x 924 = o
        # mesmo layout deslocado para cima (quadros -16 px, gráfico e mapa -28 px)
        comp = [b for b in p.get_image_info(xrefs=True) if b["width"] == COMPOSTA[0] and 900 <= b["height"] <= 1000]
        if comp:
            fonte = Image.open(io.BytesIO(doc.extract_image(comp[0]["xref"])["image"])).convert("RGB")
            dq, dg = (0, 0) if fonte.height >= 970 else (-16, -28)
            sobe = lambda b, d: (b[0], b[1] + d, b[2], min(b[3] + d, fonte.height))  # noqa: E731
            pedacos = [(q[0], fonte.crop(sobe(px, dq))) for q, px in zip(QUADROS, PX_QUADROS)]
            pedacos += [("grafico", fonte.crop(sobe(PX_GRAFICO, dg))), ("mapa", fonte.crop(sobe(PX_MAPA, dg)))]
        else:
            pedacos = [(q[0], recorte(p, q[2])) for q in QUADROS]
            pedacos += [("grafico", recorte(p, GRAFICO)), ("mapa", recorte(p, MAPA))]
        for chave, im in pedacos:
            linha[chave] = "" if vazio(im) else salvar(im, base.parent / f"{base.name}_{chave}.jpg")
        if not any(linha[q[0]] for q in QUADROS):
            avisos.append(f"p{n}: sem imagens de satélite")
        linhas.append(linha)
    col = ["bioma", "classe", "ordem", "pagina", "coords", "falsa_cor", "tonalidade", "textura", "observacoes"] + \
          [q[0] for q in QUADROS] + ["grafico", "mapa", "origem", "fonte"]
    with (DADOS / "exemplos_pastagem.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=col, delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    print(f"dados/exemplos_pastagem.csv: {len(linhas)} exemplos de pastagem cultivada "
          + ", ".join(f"{b} {n}" for b, n in cont.items()))
    for a in avisos:
        print("AVISO:", a)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
