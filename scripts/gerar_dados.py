"""
Gera dados/chave.js (lido pelo site) a partir das planilhas em dados/:

  biomas.csv        id;bioma;cor
  classes.csv       classe;nome;grupo;cor;codigo;classe_legenda   (a ordem das linhas é a ordem no site;
                    "classe" = nome no PDF, "nome" = nome na legenda Coleção 11)
  legenda_mapbiomas.txt  texto da Descrição da Legenda MapBiomas (Coleção 11). A descrição exibida no
                    site é a oficial do bioma; o texto do PDF só é usado quando a legenda não tem descrição.
  descricoes.csv    bioma;classe;descricao;observacoes;pagina
  exemplos.csv      bioma;classe;ordem;pagina;coords;falsa_cor;tonalidade;textura;observacoes;
                    landsat_seco;landsat_chuvoso;sentinel_seco;sentinel_chuvoso;google_earth;grafico;mapa
  apresentacao.txt  texto da janela "Sobre"
  legenda_mapbiomas_en.csv  descrição oficial da legenda em inglês (scripts/ler_legenda_en.py --csv)
  traducao_en.csv   pt;en — tradução dos textos para o botão EN do site (o que faltar aparece em português)
  textos_equipe.csv planilha Google da equipe (CSV baixado): tonalidade, textura, observações e limitação de cada
                    exemplo, em PT e EN; vale mais que tudo (ver aplicar_planilha)
  correcoes.csv     pagina;campo;para;motivo — correções de texto aplicadas por cima do que veio do PDF
                    (sobrevivem a uma nova importação). Campos: descricao, observacoes, coords,
                    falsa_cor, tonalidade, textura.

As planilhas são criadas por scripts/importar_pdf.py e podem ser corrigidas à mão
(Excel, separador ";"). Depois de editar, rode:

  python scripts/gerar_dados.py
"""
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from legenda_mapbiomas import descricao_oficial, ler_legenda  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
PDF = "Interpretando_o_Brasil.pdf"
LEGENDA = "Coleção 11"
QUADROS = [
    ("landsat_seco", "Landsat – seco"),
    ("landsat_chuvoso", "Landsat – chuvoso"),
    ("sentinel_seco", "Sentinel-2 – seco"),
    ("sentinel_chuvoso", "Sentinel-2 – chuvoso"),
    ("google_earth", "Google Earth"),
]


def ler(nome):
    caminho = DADOS / nome
    if not caminho.exists():
        return []
    texto = caminho.read_text(encoding="utf-8-sig")
    primeira = texto.splitlines()[0] if texto else ""
    sep = ";" if primeira.count(";") >= primeira.count(",") else ","
    return [{(k or "").strip(): (v or "").strip() for k, v in l.items()}
            for l in csv.DictReader(texto.splitlines(), delimiter=sep)]


def slug(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")


def coords(txt):
    nums = re.findall(r"-?\d+(?:\.\d+)?", txt)
    if len(nums) >= 2:
        lat, lon = float(nums[0]), float(nums[1])
        if -35 <= lat <= 6 and -75 <= lon <= -30:
            return lat, lon
    return None, None


def main():
    biomas = ler("biomas.csv")
    classes = ler("classes.csv")
    id_classe = {c["classe"]: slug(c.get("nome") or c["classe"]) for c in classes}
    leg_classe = {c["classe"]: c.get("classe_legenda", "") for c in classes}
    arq_leg = DADOS / "legenda_mapbiomas.txt"
    legenda = ler_legenda(arq_leg) if arq_leg.exists() else {}
    # descrição oficial da legenda em inglês (scripts/ler_legenda_en.py --csv); "" no bioma = todos os biomas
    norm = lambda s: re.sub(r"\s*\(beta\)", "", s).strip().lower()
    leg_en = {(norm(l["classe_legenda"]), l["bioma"]): l["descricao"] for l in ler("legenda_mapbiomas_en.csv")}
    en = {l["pt"]: l["en"] for l in ler("traducao_en.csv") if l.get("pt") and l.get("en")}
    entradas = {}
    n_of = n_en = 0

    correcoes = {}
    for c in ler("correcoes.csv"):
        correcoes.setdefault(c["pagina"], {})[c["campo"]] = c["para"]

    def corrige(linha):
        linha.update(correcoes.get(linha.get("pagina", ""), {}))
        return linha

    def oficial(classe, bioma):
        """Descrição oficial da legenda (e registra a versão oficial em inglês na tradução)."""
        nonlocal n_of, n_en
        if not leg_classe[classe]:
            return None
        of = descricao_oficial(legenda, leg_classe[classe], bioma)
        if of:
            of = re.sub(r"([a-zà-ú])\.([A-ZÁÉÍÓÚ])", r". ", of)  # "país.Em" -> "país. Em"
            n_of += 1
            lc = norm(leg_classe[classe])
            of_en = leg_en.get((lc, bioma)) or leg_en.get((lc, ""))
            if of_en:
                en[of] = of_en  # a descrição oficial em inglês substitui a tradução da planilha
                n_en += 1
        return of

    for d in map(corrige, ler("descricoes.csv")):
        if d["classe"] not in id_classe:
            print(f"AVISO: classe '{d['classe']}' não está em classes.csv")
            continue
        k = f'{id_classe[d["classe"]]}|{d["bioma"]}'
        of = oficial(d["classe"], d["bioma"])
        entradas[k] = {
            "descricao": of or d.get("descricao", ""), "fonte": "legenda" if of else "chave",
            "observacoes": d.get("observacoes", ""),
            "pagina": None, "exemplos": [],
        }

    # limitação de interpretação da classe, por exemplo (scripts/gerar_limitacoes.py + coluna "equipe")
    limit = {(l["pagina"], l["ordem"]): {c: l[c] for c in ("equipe", "nota", "geral") if l.get(c)}
             for l in ler("limitacoes.csv")}

    # + exemplos de pastagem cultivada da apresentação de pastagem (scripts/importar_pastagem.py), depois dos da chave
    exemplos = sorted(map(corrige, ler("exemplos.csv") + ler("exemplos_pastagem.csv")), key=lambda e: int(e.get("ordem") or 0))
    n_img = 0
    for e in exemplos:
        if e["classe"] not in id_classe:
            continue
        k = f'{id_classe[e["classe"]]}|{e["bioma"]}'
        if k not in entradas:  # ficha só com exemplo (sem página de descrição nos slides)
            of = oficial(e["classe"], e["bioma"])
            entradas[k] = {"descricao": of or "", "fonte": "legenda" if of else "chave", "observacoes": "",
                           "pagina": None, "exemplos": []}
        ent = entradas[k]
        lat, lon = coords(e.get("coords", ""))
        imgs = [{"src": e[q], "rotulo": r} for q, r in QUADROS if e.get(q)]
        n_img += len(imgs)
        ent["exemplos"].append({
            "lat": lat, "lon": lon, "coords": e.get("coords", ""),
            "falsa_cor": e.get("falsa_cor", ""), "tonalidade": e.get("tonalidade", ""),
            "textura": e.get("textura", ""), "observacoes": e.get("observacoes", ""),
            "limitacao": limit.get((e.get("pagina", ""), e.get("ordem", "")), {}),
            "pagina": None,
            "imagens": imgs, "grafico": e.get("grafico", ""), "mapa": e.get("mapa", ""),
        })

    # páginas do PDF gerado por scripts/gerar_pdf.py: 1 capa, 2 apresentação, depois, para cada bioma, uma página de
    # abertura e, para cada ficha (na ordem das classes), uma página por exemplo, com a descrição da ficha, as imagens,
    # os atributos, as observações e a limitação (ficha sem exemplo: uma página só com a descrição)
    n = 3
    pag_bioma = {}
    for b in biomas:
        pag_bioma[b["id"]] = n
        n += 1
        for c in classes:
            ent = entradas.get(f'{id_classe[c["classe"]]}|{b["id"]}')
            if ent:
                ent["pagina"] = n
                for ex in ent["exemplos"]:
                    ex["pagina"] = n
                    n += 1
                if not ent["exemplos"]:
                    n += 1

    # observações e limitação de cada exemplo (o site mostra as do exemplo aberto, ao lado da descrição): a
    # observação da ficha + a do exemplo, sem repetir textos iguais; limitação = equipe + nota + texto-base.
    for ent in entradas.values():
        obs_ficha = ent["observacoes"]
        ent["observacoes"] = [i["texto"] for i in agrupar([(None, obs_ficha)], 0)]
        for x in ent["exemplos"]:
            lim = x["limitacao"]
            x["observacoes"] = [i["texto"] for i in agrupar([(None, obs_ficha), (1, x["observacoes"])], 1)]
            x["limitacao"] = [i["texto"] for i in agrupar([(1, lim.get(c, "")) for c in ("equipe", "nota", "geral")], 1)]
            x["limitacao_auto"] = not lim.get("equipe")

    aplicar_planilha(entradas, biomas, classes, id_classe, en)

    grupos = []
    for c in classes:
        if c["grupo"] not in grupos:
            grupos.append(c["grupo"])
    apres = DADOS / "apresentacao.txt"
    texto_apres = apres.read_text(encoding="utf-8").strip() if apres.exists() else ""
    for pt, ing in REMOVER_APRESENTACAO:  # frases retiradas da apresentação (vale também para a tradução)
        if pt in texto_apres:
            antigo, texto_apres = texto_apres, re.sub(r"\s{2,}", " ", texto_apres.replace(pt, "")).strip()
            if antigo in en:
                en[texto_apres] = re.sub(r"\s{2,}", " ", en[antigo].replace(ing, "")).strip()
    dados = {
        "apresentacao": texto_apres,
        "pdf": PDF if (RAIZ / PDF).exists() else "",
        "legenda": LEGENDA,
        "biomas": [{"id": b["id"], "nome": b["bioma"], "cor": b["cor"], "pagina": pag_bioma[b["id"]]} for b in biomas],
        "grupos": grupos,
        "classes": [{"id": id_classe[c["classe"]], "nome": c.get("nome") or c["classe"], "grupo": c["grupo"],
                     "cor": c["cor"], "codigo": c.get("codigo", "")} for c in classes],
        "entradas": entradas,
        # tradução para inglês: texto em português -> inglês (dados/traducao_en.csv, editável no Excel)
        "en": en,
    }
    destino = DADOS / "chave.js"
    destino.write_text(
        "// Gerado por scripts/gerar_dados.py — não edite à mão; edite as planilhas em dados/\n"
        "window.CHAVE = " + json.dumps(dados, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )
    n_ex = sum(len(v["exemplos"]) for v in entradas.values())
    print(f"correções aplicadas: {sum(len(v) for v in correcoes.values())}")
    print(f"{destino.relative_to(RAIZ)}: {len(classes)} classes, {len(biomas)} biomas, "
          f"{len(entradas)} fichas ({n_of} com descrição da legenda {LEGENDA}), {n_ex} exemplos, "
          f"{n_img} imagens de satélite; {n_en} descrições com o texto oficial em inglês")
    versionar()


# 05/12/2026: frase retirada da apresentação a pedido da Ana Paula (português, inglês)
REMOVER_APRESENTACAO = [
    ("A construção da chave foi realizada em colaboração com especialistas em interpretação visual de imagens de "
     "satélite no âmbito do projeto MapBiomas.",
     "The criteria were built in collaboration with specialists in visual interpretation of satellite images within "
     "the MapBiomas project."),
]

PLANILHA = "https://docs.google.com/spreadsheets/d/13tTp_KTONkgidRgE7Pg4CIIrBlPud5PFzTrWXREPZC4/edit"


def aplicar_planilha(entradas, biomas, classes, id_classe, en):
    """Textos editados pela equipe na planilha Google "Interpretando o Brasil – textos do site" (PLANILHA), baixada
    como CSV em dados/textos_equipe.csv. O que está na planilha vale mais que os slides e as correções automáticas.
    Cada linha é um exemplo, achado pelas coordenadas (ou, se não achar, por bioma + classe + nº do exemplo).
    Observações e limitação: um parágrafo por linha da célula. A coluna EN só é usada se tiver o mesmo número de
    linhas e não for a tradução antiga de um texto que mudou."""
    arq = DADOS / "textos_equipe.csv"
    if not arq.exists():
        return
    with arq.open(encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.reader(f))
    cab, linhas = linhas[0], linhas[1:]
    col = {n: i for i, n in enumerate(cab)}
    id_bioma = {b["bioma"]: b["id"] for b in biomas}
    id_nome = {c.get("nome") or c["classe"]: id_classe[c["classe"]] for c in classes}
    norm = lambda s: re.sub(r"\s+", "", s or "")  # noqa: E731
    paras = lambda s: [x.strip() for x in (s or "").splitlines() if x.strip()]  # noqa: E731
    n_alt, sem_en, nao_achou = 0, [], []
    for r in linhas:
        g = lambda n: r[col[n]] if col.get(n) is not None and col[n] < len(r) else ""  # noqa: E731
        k = f'{id_nome.get(g("classe"), "?")}|{id_bioma.get(g("bioma"), "?")}'
        ent = entradas.get(k)
        exs = ent["exemplos"] if ent else []
        x = next((x for x in exs if norm(f'{x["lat"]}, {x["lon"]}') == norm(g("coordenadas (não editar)"))), None)
        if x is None and g("exemplo").isdigit() and 0 < int(g("exemplo")) <= len(exs):
            x = exs[int(g("exemplo")) - 1]
        if x is None:
            nao_achou.append(f'{g("bioma")} / {g("classe")} / exemplo {g("exemplo")}')
            continue
        for campo, nome in (("tonalidade", "tonalidade"), ("textura", "textura")):
            if g(nome).strip() and g(nome).strip() != x[campo]:
                x[campo] = g(nome).strip()
                n_alt += 1
        for campo, nome in (("observacoes", "observações"), ("limitacao", "limitação de interpretação")):
            novo, antigo = paras(g(nome)), x[campo]
            if novo != antigo:
                x[campo] = novo
                n_alt += 1
                if campo == "limitacao":
                    x["limitacao_auto"] = False
            ingl = paras(g(nome + " (EN)"))
            antigo_en = [en.get(s, "") for s in antigo]
            if len(ingl) == len(novo):
                for pt, tr in zip(novo, ingl):
                    if pt not in antigo and tr in antigo_en:  # texto mudou e a tradução ficou a antiga
                        if pt not in en:
                            sem_en.append(pt[:60])
                    elif tr:
                        en[pt] = tr
            elif novo != antigo:
                sem_en.extend(s[:60] for s in novo if s not in en)
    print(f"planilha da equipe: {n_alt} campos alterados")
    for s in nao_achou:
        print("AVISO: linha da planilha sem exemplo correspondente:", s)
    for s in sem_en:
        print("AVISO: texto editado sem tradução (aparece em português no EN):", s)


def _chave(s):
    return re.sub(r"\W+", "", s.lower())


def agrupar(itens, n_ex):
    """[(nº do exemplo ou None = ficha, texto)] -> [{"ex": [...], "texto": ...}], juntando textos iguais (ou quase,
    p. ex. só a pontuação diferente). "ex" vazio = vale para a ficha toda."""
    import difflib
    grupos = []
    for ex, txt in itens:
        if not txt:
            continue
        k = _chave(txt)
        g = next((g for g in grupos if difflib.SequenceMatcher(None, k, g["k"]).ratio() >= 0.95), None)
        if g is None:
            g = {"k": k, "texto": txt, "ex": set()}
            grupos.append(g)
        g["ex"].add(ex)
    out = []
    for g in grupos:
        ex = [] if None in g["ex"] or len(g["ex"]) == n_ex or n_ex <= 1 else sorted(g["ex"])
        out.append({"ex": ex, "texto": g["texto"]})
    return out


def versionar():
    """Põe ?v=<hash do conteúdo> nos endereços de chave.js, app.js e style.css no index.html, para o navegador
    não usar uma cópia antiga em cache depois de uma atualização."""
    import hashlib
    html = RAIZ / "index.html"
    t = html.read_text(encoding="utf-8")
    for arq in ("dados/chave.js", "assets/app.js", "assets/style.css"):
        h = hashlib.md5((RAIZ / arq).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
        t = re.sub(re.escape(arq) + r'(\?v=\w+)?"', f'{arq}?v={h}"', t)
    html.write_text(t, encoding="utf-8")


if __name__ == "__main__":
    main()
