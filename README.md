# Interpretando o Brasil

Versão web da **Chave de Interpretação Visual para Imagens de Satélite – Interpretando o Brasil** (MapBiomas): as classes de cobertura e uso da terra em cada bioma brasileiro, com imagens Landsat e Sentinel-2 (seco e chuvoso), Google Earth, série temporal de NDVI e os padrões de interpretação (tonalidade, textura, falsa-cor).

Há dois modos de navegação:

- **Por bioma:** você escolhe um bioma e vê todas as classes que têm ficha nele, agrupadas e com filtro por grupo.
- **Por classe:** você escolhe uma classe e vê como ela aparece em cada bioma. Dá para comparar só os biomas que quiser.

Clicar num card abre a ficha completa. Ela traz a descrição, as observações, os exemplos (cada um com 5 imagens que podem ser ampliadas, a série temporal, o mapa de localização e as coordenadas com link para o Google Maps) e o link para a página correspondente do PDF. O endereço da página guarda o filtro e a ficha aberta, então dá para compartilhar o link de uma ficha específica.

## Autores

Ana Paula Matos e Silva, Amanda Rosa Falcão, Ana Paula Carlos Assunção, Poliana Vieira e Guilherme Vaz – Laboratório de Sensoriamento Remoto e Geoprocessamento (LAPIG/UFG). Site: https://lapig-ufg.github.io/interpretando-o-brasil/.

## Legenda

O site segue a **legenda MapBiomas Coleção 11**: nomes, códigos, cores e descrições por bioma. A descrição exibida em cada ficha é a oficial (`dados/legenda_mapbiomas.txt`, extraída do PDF da legenda). O texto do PDF da chave só aparece quando a legenda não tem descrição para aquela classe e bioma, e nesse caso a ficha mostra um aviso. Para trocar de coleção, substitua `dados/legenda_mapbiomas.txt` e ajuste os nomes, cores e códigos em `dados/classes.csv` (e no dicionário `CLASSES` de `scripts/importar_pdf.py`).

A revisão do PDF em relação às Coleções 10 e 11 fica na pasta local `revisao/`, que não é publicada.

## Correções automáticas (site e PDF)

- `scripts/correcoes_automaticas.py` gera `dados/correcoes.csv`, com a padronização de tonalidade, textura e falsa-cor, as observações revisadas e a limpeza automática dos textos novos (rótulo "Observações:" repetido, observação digitada no campo da textura, digitação, decimal com vírgula).
- `scripts/gerar_dados.py` aplica essas correções e as descrições oficiais da legenda no site.
- **Português / inglês:** o botão PT | EN do site troca a interface e o conteúdo. As descrições das classes em inglês são as oficiais da legenda Coleção 11 (`dados/legenda_mapbiomas_en.csv`, extraídas por `scripts/ler_legenda_en.py --csv` do PDF da planilha "Descrição Detalhada", aba EN). Os demais textos (observações, limitações, apresentação, tonalidade, textura) vêm de `dados/traducao_en.csv` (colunas `pt;en`, editável no Excel). O que faltar na planilha aparece em português. Os rótulos gravados dentro das imagens e o PDF continuam em português.
- **Soja:** os exemplos de Soja dos slides entram como Lavoura Temporária, e a limitação desses exemplos diz que, para identificar o tipo de cultivo, é necessário usar mais de duas imagens por ano (`POR_ORIGEM` em `scripts/gerar_limitacoes.py`).
- **Observações e limitações** aparecem ao lado da descrição e mudam com o exemplo aberto: `gerar_dados.py` junta a observação da ficha com a do exemplo, sem repetir textos iguais. No PDF, ficam na página de cada exemplo.
- `scripts/gerar_limitacoes.py` preenche com um texto-base por classe o campo "Limitação de interpretação da classe" de cada exemplo (`dados/limitacoes.csv`). A coluna `equipe` dessa planilha é o complemento da equipe e nunca é sobrescrita.
- `scripts/gerar_pdf.py` gera o PDF do site (`Interpretando_o_Brasil.pdf`) a partir dos mesmos dados do site (`dados/chave.js`), e não a partir do PDF exportado dos slides. O PDF tem capa, apresentação, como citar, sumário, uma abertura por bioma e uma página por exemplo, com a descrição da ficha, as imagens, a série temporal, o mapa, os atributos, as observações e a limitação. A numeração é a mesma usada nos links "ver no PDF" do site. É impresso pelo Microsoft Edge em modo headless (rode no PowerShell ou no prompt do Windows).

O que depende da equipe está na lista de pendências (pasta local `revisao/`, não publicada).

## Estrutura

```
index.html, assets/          site (HTML/CSS/JS estático, sem build)
Interpretando_o_Brasil.pdf   PDF gerado dos dados do site (download e links "ver no PDF")
dados/biomas.csv             biomas
dados/classes.csv            classes: grupo, cor e código da legenda MapBiomas
dados/descricoes.csv         bioma x classe: descrição e observações
dados/exemplos.csv           um exemplo por linha: coordenadas, falsa-cor, tonalidade,
                             textura, observações, caminhos das imagens, página do PDF
dados/apresentacao.txt       texto da janela "Sobre"
dados/chave.js               gerado (é o que o site lê)
img/<bioma>/<classe>/        recortes das páginas de exemplo
scripts/importar_pdf.py      PDF -> CSVs + imagens
scripts/gerar_dados.py       CSVs -> dados/chave.js
```

## Atualizar o conteúdo

**Textos (planilha da equipe):** tonalidade, textura, observações e limitação de cada exemplo, em português e inglês, ficam na planilha Google [Interpretando o Brasil – textos do site](https://docs.google.com/spreadsheets/d/13tTp_KTONkgidRgE7Pg4CIIrBlPud5PFzTrWXREPZC4/edit), uma linha por exemplo. O que está nela vale mais que os slides e as correções automáticas. Para publicar, baixe a planilha como CSV (Arquivo → Fazer download → .csv) em `dados/textos_equipe.csv` e rode `gerar_dados.py` e `gerar_pdf.py`. O `gerar_dados.py` avisa sobre linhas sem exemplo correspondente e sobre textos editados sem tradução. Exemplos novos vindos dos slides precisam ganhar uma linha na planilha.

**Pastagem cultivada:** as fichas de Pastagem recebem também os exemplos de pastagem cultivada da apresentação "Interpretando o brasil: pastagem" (Google Slides). Baixe o PDF e rode `python scripts/importar_pastagem.py "caminho/Interpretando o brasil_ pastagem.pdf"`, depois os passos de sempre (a partir de `correcoes_automaticas.py`). Saem `dados/exemplos_pastagem.csv` e `img/pastagem_cultivada/`. As observações desses slides não entram; ficam de fora repetidos, pontos fora do bioma da aba e as páginas em `PULAR`.

**A partir de uma nova versão dos slides:** no Google Slides, Arquivo → Fazer download → PDF. Depois (precisa de `pip install pymupdf pillow`):

```
python scripts/importar_pdf.py "caminho/Interpretando o brasil.pdf"
python scripts/correcoes_automaticas.py
python scripts/gerar_limitacoes.py
python scripts/gerar_dados.py
python scripts/gerar_pdf.py
```

O PDF exportado dos slides NÃO vai para o site: o `gerar_pdf.py` gera o PDF a partir dos dados do site. O importador avisa sobre páginas sem imagem e classes que ele não conhece. Uma classe nova precisa ser acrescentada no dicionário `CLASSES` do script, com grupo, cor e código (outros nomes da mesma classe vão em `SINONIMOS`).

**Correções pontuais de texto:** edite `dados/descricoes.csv` ou `dados/exemplos.csv` no Excel (separador `;`) e rode `python scripts/gerar_dados.py`. Atenção: uma nova importação do PDF sobrescreve esses CSVs. O ideal é corrigir também no PDF.

Para conferir, abra o `index.html` no navegador. Funciona direto do disco, sem servidor.

## Publicar no GitHub Pages

No GitHub, vá em **Settings → Pages → Source: Deploy from a branch → main / (root)**. O site fica em `https://<usuario>.github.io/<repositorio>/`.
