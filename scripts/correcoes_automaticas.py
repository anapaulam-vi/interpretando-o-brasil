"""
Gera dados/correcoes.csv com as correções que podem ser feitas sem decisão da equipe:

  - tonalidade padronizada no feminino (Escura / Média / Clara);
  - textura padronizada ("Rugosa e Heterogênea", "Lisa e Homogênea"...);
  - falsa-cor com a ordem R-G-B real das composições (Landsat B5-B6-B4, Sentinel-2 B11-B8-B4; o PDF dizia
    B6-B5-B4 e B8-B11-B4, o que não bate com as cores das imagens) e p. 57 (tinha a textura repetida);
  - erros de digitação e decimais com vírgula nas observações (texto revisado à mão abaixo);
  - mapas de localização errados: p. 104 (mostrava o Brasil inteiro, sem ponto) é redesenhado a partir
    da coordenada; p. 257 (mapa da Caatinga numa ficha do Pampa, sem coordenada) é retirado.

As descrições das classes NÃO entram aqui: o site e o PDF corrigido usam direto a descrição
oficial da legenda (dados/legenda_mapbiomas.txt).

Uso: python scripts/correcoes_automaticas.py   (depois: gerar_limitacoes.py, gerar_dados.py e gerar_pdf.py)
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerar_mapa_localizacao import desenhar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"

TONALIDADE = {"escuro": "Escura", "escura": "Escura", "médio": "Média", "média": "Média",
              "claro": "Clara", "clara": "Clara"}
FALSA_COR = "Landsat (B5, B6, B4); Sentinel (B11, B8, B4)"

# página -> "redesenhar" (mapa novo a partir da coordenada) ou "" (retirar o mapa)
MAPAS = {}  # 05/12/2026: os mapas das antigas p. 104 e 257 foram corrigidos nos slides

# exemplos movidos para um ponto dentro do bioma, mantendo a classe (decisão de 08/11/2026);
# imagens refeitas com scripts/refazer_exemplo.py (Google Earth fica pendente)
# 08/11/2026: os pontos encontrados para o Pantanal (Lavoura Temporária e Silvicultura) não eram das classes
# (erro do mapa nesses pixels); a escolha de um ponto verificado ficou com a equipe.
REFAZER = {}
QUADROS_REFEITOS = ["landsat_seco", "landsat_chuvoso", "sentinel_seco", "sentinel_chuvoso", "grafico", "mapa"]

OBS = {  # texto original do PDF -> observação revisada (vale onde quer que o texto original apareça;
         # se a equipe reescrever a observação nos slides, a revisão deixa de ser aplicada)
    'Degradação em Florestal é mantido como classe Florestal até a perda da vegetação em níveis irreversíveis. O processo de regeneração é considerado apenas quando o porte da floresta se assemelha ao natural.':
        'Florestas degradadas são mantidas na classe Formação Florestal até a perda irreversível da vegetação. A regeneração só é considerada quando o porte da floresta se assemelha ao natural.',
    'NDVI alto (0.9) e baixa variação por sazonalidade':
        'NDVI alto (0,9) e baixa variação por sazonalidade.',
    'Savanas alagadas são consideradas na classe de “Campo Alagado e Áreas Pantanosas':
        'Savanas alagadas são consideradas na classe “Campo Alagado e Área Pantanosa”.',
    'Mesmo que no período seco não tenha aguá, ainda é considerado Rio, Lago e Oceano':
        'Mesmo que no período seco não tenha água, ainda é considerado Rio, Lago e Oceano.',
    'Vegetação florestal bem marcada entorno de grandes rios e em área rebaixada (com bastante umidade). NDVI acima de 0.8 e sem variação com sazonalidade. Apicuns associados.':
        'Vegetação florestal bem marcada em torno de grandes rios e em área rebaixada (com bastante umidade). NDVI acima de 0,8 e sem variação com a sazonalidade. Apicuns associados.',
    'Delimitação (em talhões) com textura rugosa e homogênea - indica uma mesma espécie. essas ‘falhas’ na área pode significar espécies de silvicultura que cai as folhas ou uma plantação que não teve um bom manejo/planta não se desenvolveu. NDVI subindo de 0.2 para 0.8, indicando um plantio e estabilizando em 0.8 por anos indicando espécie arbórea e uma queda brusca, indicando a colheita.Tonalidade muito escuro, puxado para o marrom, na silvicultura pode significar uma silvicultura velha':
        'Delimitação (em talhões) com textura rugosa e homogênea, indicando uma mesma espécie. Essas ‘falhas’ na área podem significar espécies de silvicultura que perdem as folhas ou uma plantação que não teve um bom manejo (plantas que não se desenvolveram). NDVI subindo de 0,2 para 0,8, indicando o plantio, estável em 0,8 por anos, indicando espécie arbórea, e uma queda brusca, indicando a colheita. Tonalidade muito escura, puxada para o marrom, na silvicultura pode significar uma silvicultura velha.',
    'Relevo montanhoso e altas altitudes - Uma das características da Mata Atlântica. NDVI Média de gramínea.':
        'Relevo montanhoso e altas altitudes, uma das características da Mata Atlântica. NDVI médio, típico de gramínea.',
    'Coloração indicativa de ausência de vegetação mais umidade. NDVI baixo e constante':
        'Coloração indicativa de ausência de vegetação e presença de umidade. NDVI baixo e constante.',
    'Delimitação com textura lisa (para este nível de detalhe de imagem) e homogênea - ver diferença da florestal ao lado. NDVI baixo com aumento para acima 0.8, indicando um cultivo de espécie arbórea. Esse formato de Silvicultura dentre formações florestais são comuns no bioma Mata Atlântica':
        'Delimitação com textura lisa (para este nível de detalhe da imagem) e homogênea; ver a diferença em relação à formação florestal ao lado. NDVI baixo com aumento para acima de 0,8, indicando o cultivo de espécie arbórea. Esse formato de silvicultura em meio a formações florestais é comum no bioma Mata Atlântica.',
    'NDVI abaixo de 0.15 aponta uma ausência de vegetação. Manchas de solo exposto e lagoas próximas indicam a atividade de mineração.':
        'NDVI abaixo de 0,15 aponta ausência de vegetação. Manchas de solo exposto e lagoas próximas indicam a atividade de mineração.',
    'Delimitação que indica que a área houve um desmatamento da vegetação nativa. Manchas características de áreas que sofrem alagamento - característico do bioma pantanal. Solo exposto em regiões de alagamento em que a gramínea exótica não sobrevive. Bebedouros para gado. NDVI Média de gramínea.':
        'Delimitação que indica que houve desmatamento da vegetação nativa. Manchas características de áreas que sofrem alagamento, típicas do bioma Pantanal. Solo exposto em regiões de alagamento em que a gramínea exótica não sobrevive. Bebedouros para gado. NDVI médio, típico de gramínea.',
    'Padrão de pequenos talhões, essa coloração é indicativa de umidade (vermelho + azul) e tem dutos de irrigação - características de plantio de arroz. Padrão varia de 0.2 a 1 em alguns meses e volta a 0.2 novamente - indica cultivo e colheita':
        'Padrão de pequenos talhões; a coloração indica umidade (vermelho + azul) e há dutos de irrigação, características do plantio de arroz. O NDVI varia de 0,2 a 1 em alguns meses e volta a 0,2, indicando cultivo e colheita.',
}


DECIMAL = re.compile(r"(\d)\.(\d)")  # "NDVI 0.8" -> "NDVI 0,8" nas observações


# 05/12/2026, pedidos da Ana Paula:
# nota no começo da observação dos exemplos que vieram de outra classe dos slides (coluna "origem")
NOTA_ORIGEM = {"Arroz": "É um cultivo de arroz.",
               "Cana-de-açúcar": "É um cultivo de cana-de-açúcar, que é do tipo semi-perene.",
               "Dendê": "É um cultivo de dendê."}
# frase acrescentada no fim da observação da ficha (página de descrição), por classe
ACRESCENTAR_OBS = {"Afloramento Rochoso": "Pode apresentar vegetação rupestre."}
# observação substituída na ficha e nos exemplos de (bioma, classe)
TROCAR_OBS = {("pampa", "Campo Alagado e Área Pantanosa"):
              "Área pantanosa. Não são considerados os campos com alagamentos sazonais nem os campos úmidos."}


def ler(nome):
    return list(csv.DictReader((DADOS / nome).open(encoding="utf-8-sig"), delimiter=";"))


TEXTURA = re.compile(r"^\s*(rugos[ao]|lis[ao])\s+e\s+(heterog[êe]ne[ao]|homog[êe]ne[ao])\b[\s.,;:-]*(.*)$", re.I | re.S)
# erros de digitação nas observações novas dos slides (05/12/2026)
DIGITACAO = [(" esposta entre", " Resposta entre"), ("aguá", "água"), ("entre os hanks", "entre os tanques"),
             ("colheita.Tonalidade", "colheita. Tonalidade"), ("do ndvi", "do NDVI"),
             ("plantada a exotica", "plantada a exótica"), ("Pastagem Plantada", "Pastagem plantada")]


def _chave(s):
    return re.sub(r"\W+", "", s.lower())


def revisada(t):
    """Observação revisada à mão (OBS) para este texto, aceitando pequenas diferenças de digitação nos slides."""
    import difflib
    if t in OBS:
        return OBS[t]
    k = _chave(t)
    for orig, rev in OBS.items():
        if k and difflib.SequenceMatcher(None, k, _chave(orig)).ratio() >= 0.9:
            return rev
    return None


def limpar_obs(t):
    """Tira o rótulo "Observações:" repetido no texto, espaço antes de ponto, erros de digitação conhecidos e
    decimal com ponto; começa com maiúscula e termina com ponto."""
    if not t:
        return t
    t = re.sub(r"^esposta ", "Resposta ", t.strip())
    t = re.sub(r"^\s*(Observa[çc](ão|ões|oes|ao)\s*:\s*)+", "", t, flags=re.I).strip()
    t = re.sub(r"\s+([.,;])", r"\1", t)
    for de, para in DIGITACAO:
        t = t.replace(de, para)
    t = DECIMAL.sub(r"\1,\2", t)
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    if t and t[-1] not in ".!?":
        t += "."
    return t


def separa_textura(t):
    """Textura com texto a mais (observação digitada no campo da textura) -> (textura, resto)."""
    m = TEXTURA.match(t or "")
    if not m or not m.group(3).strip():
        return t, ""
    return f"{m.group(1)} e {m.group(2)}", m.group(3).strip()


def textura(t):
    if not t:
        return t
    if " e " not in t and len(t.split()) == 2:  # "Rugosa heterogênea" -> "Rugosa e heterogênea"
        t = " e ".join(t.split())
    partes = [p.strip().lower() for p in t.split(" e ")]
    if len(partes) != 2:
        return t
    a = {"rugosa": "Rugosa", "rugoso": "Rugosa", "lisa": "Lisa", "liso": "Lisa"}.get(partes[0], partes[0].title())
    b = {"heterogênea": "Heterogênea", "heterogêneo": "Heterogênea",
         "homogênea": "Homogênea", "homogêneo": "Homogênea"}.get(partes[1], partes[1].title())
    return f"{a} e {b}"


def main():
    linhas = []
    extra = DADOS / "exemplos_pastagem.csv"  # pastagem cultivada (scripts/importar_pastagem.py)
    for e in ler("exemplos.csv") + (ler("exemplos_pastagem.csv") if extra.exists() else []):
        p = e["pagina"]
        ton = TONALIDADE.get(e["tonalidade"].strip().lower(), e["tonalidade"])
        if ton != e["tonalidade"]:
            linhas.append((p, "tonalidade", ton, "tonalidade no feminino"))
        tex, resto = separa_textura(e["textura"])
        tex = textura(tex)
        if tex != e["textura"]:
            linhas.append((p, "textura", tex, "concordância da textura" if not resto
                           else "observação digitada no campo da textura"))
        obs = e["observacoes"]
        if resto and not obs:
            obs = resto
        if e["falsa_cor"] and e["falsa_cor"] != FALSA_COR:
            motivo = ("falsa-cor com a textura repetida" if not e["falsa_cor"].startswith("Vermelho")
                      else "ordem R-G-B das bandas da falsa-cor")
            linhas.append((p, "falsa_cor", FALSA_COR, motivo))
        if p in REFAZER:
            lat, lon = REFAZER[p]
            linhas.append((p, "coords", f"{lat}, {lon}", "ponto movido para dentro do bioma, mesma classe"))
            for q in QUADROS_REFEITOS:
                arq = f"img/corrigidos/p{p}_{q}.jpg"
                if (RAIZ / arq).exists():
                    linhas.append((p, q, arq, "imagem refeita para o novo ponto"))
            linhas.append((p, "google_earth", "", "imagem Google Earth pendente para o novo ponto"))
        if p in MAPAS:
            if MAPAS[p] == "redesenhar":
                lat, lon = (float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", e["coords"])[:2])
                destino = f"img/corrigidos/p{p}_{e['bioma']}_mapa.jpg"
                desenhar(e["bioma"], lat, lon, RAIZ / destino)
                linhas.append((p, "mapa", destino, "mapa de localização redesenhado a partir da coordenada"))
            else:
                linhas.append((p, "mapa", "", "mapa de localização de outro bioma retirado"))
        nova = revisada(obs) or limpar_obs(obs)
        nova = TROCAR_OBS.get((e["bioma"], e["classe"]), nova)
        if e.get("origem") in NOTA_ORIGEM:
            nova = " ".join(x for x in (NOTA_ORIGEM[e["origem"]], nova) if x)
        if nova != e["observacoes"]:
            linhas.append((p, "observacoes", nova, "revisão do texto da observação" if revisada(obs) else
                           "revisão automática (rótulo repetido, digitação, pontuação, decimal com vírgula)"))
    for d in ler("descricoes.csv"):
        nova = revisada(d["observacoes"]) or limpar_obs(d["observacoes"])
        nova = TROCAR_OBS.get((d["bioma"], d["classe"]), nova)
        if d["classe"] in ACRESCENTAR_OBS and ACRESCENTAR_OBS[d["classe"]] not in nova:
            nova = " ".join(x for x in (nova, ACRESCENTAR_OBS[d["classe"]]) if x)
        if nova != d["observacoes"]:
            linhas.append((d["pagina"], "observacoes", nova, "revisão do texto da observação" if revisada(d["observacoes"])
                           else "revisão automática (rótulo repetido, digitação, pontuação, decimal com vírgula)"))
    with (DADOS / "correcoes.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["pagina", "campo", "para", "motivo"])
        w.writerows(sorted(linhas, key=lambda l: (int(l[0]) if str(l[0]).isdigit() else 10 ** 6, str(l[0]), l[1])))
    print(f"dados/correcoes.csv: {len(linhas)} correções")


if __name__ == "__main__":
    main()
