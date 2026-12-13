#!/usr/bin/env python3
"""Atualiza o catálogo OPDS do Primário.

Lê as edições em edicoes/ (Primario_AAAA-MM-DD.epub, .pdf e .jpg da capa),
mantém só as mais recentes e gera opds.xml (para o KOReader) e index.html.
Os EPUBs avulsos em leituras/ também entram no catálogo e nunca são podados.

Uso: python3 scripts/atualizar_catalogo.py [--manter 14]
"""
import argparse
import datetime as dt
import html
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

BASE_URL = "https://danielmaniezo.github.io/primario/"
RAIZ = Path(__file__).resolve().parent.parent
EDICOES = RAIZ / "edicoes"
LEITURAS = RAIZ / "leituras"
PADRAO = re.compile(r"^Primario_(\d{4}-\d{2}-\d{2})\.(epub|pdf|jpg)$")

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
        "sexta-feira", "sábado", "domingo"]

TIPOS = {
    "epub": "application/epub+zip",
    "pdf": "application/pdf",
}


def por_extenso(d: dt.date) -> str:
    return f"{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


def listar_edicoes():
    edicoes = {}
    for arq in EDICOES.glob("Primario_*"):
        m = PADRAO.match(arq.name)
        if m:
            edicoes.setdefault(m.group(1), {})[m.group(2)] = arq
    return dict(sorted(edicoes.items(), reverse=True))


def titulo_epub(arq: Path) -> str:
    """Lê o dc:title do EPUB; se falhar, usa o nome do arquivo."""
    try:
        with zipfile.ZipFile(arq) as z:
            for nome in z.namelist():
                if nome.endswith(".opf"):
                    m = re.search(r"<dc:title[^>]*>(.*?)</dc:title>",
                                  z.read(nome).decode("utf-8"), re.S)
                    if m:
                        return html.unescape(m.group(1).strip())
    except Exception:
        pass
    return arq.stem.replace("_", " ")


def listar_leituras():
    if not LEITURAS.exists():
        return []
    arqs = sorted(LEITURAS.glob("*.epub"), key=lambda a: a.stat().st_mtime, reverse=True)
    return [(arq, titulo_epub(arq)) for arq in arqs]


def podar(edicoes, manter):
    datas = list(edicoes)
    for data in datas[manter:]:
        for arq in edicoes[data].values():
            arq.unlink()
        del edicoes[data]
    return edicoes


def gerar_opds(edicoes, leituras, agora):
    entradas = []
    for data, arqs in edicoes.items():
        d = dt.date.fromisoformat(data)
        links = []
        for ext in ("epub", "pdf"):
            if ext in arqs:
                links.append(
                    f'    <link rel="http://opds-spec.org/acquisition" '
                    f'href="{BASE_URL}edicoes/{arqs[ext].name}" type="{TIPOS[ext]}" '
                    f'title="{ext.upper()}"/>'
                )
        if "jpg" in arqs:
            for rel in ("http://opds-spec.org/image",
                        "http://opds-spec.org/image/thumbnail"):
                links.append(f'    <link rel="{rel}" href="{BASE_URL}edicoes/{arqs["jpg"].name}" '
                             f'type="image/jpeg"/>')
        if not any("acquisition" in l for l in links):
            continue
        entradas.append(f"""  <entry>
    <title>{escape("Primário — " + por_extenso(d))}</title>
    <id>urn:primario:{data}</id>
    <updated>{data}T07:00:00-03:00</updated>
    <author><name>Primário</name></author>
    <dc:language>pt-BR</dc:language>
    <content type="text">{escape("Edição de " + por_extenso(d))}</content>
{chr(10).join(links)}
  </entry>""")
    for arq, titulo in leituras:
        entradas.append(f"""  <entry>
    <title>{escape("Leitura — " + titulo)}</title>
    <id>urn:primario:leitura:{escape(arq.stem)}</id>
    <updated>{agora}</updated>
    <author><name>Primário</name></author>
    <content type="text">Leitura avulsa</content>
    <link rel="http://opds-spec.org/acquisition" href="{BASE_URL}leituras/{arq.name}" type="{TIPOS['epub']}" title="EPUB"/>
  </entry>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:dc="http://purl.org/dc/terms/"
      xmlns:opds="http://opds-spec.org/2010/catalog">
  <id>urn:primario:catalogo</id>
  <title>Primário</title>
  <subtitle>Finanças públicas, mercados e o resto que importa</subtitle>
  <updated>{agora}</updated>
  <author><name>Primário</name></author>
  <link rel="self" href="{BASE_URL}opds.xml" type="application/atom+xml;profile=opds-catalog;kind=acquisition"/>
  <link rel="start" href="{BASE_URL}opds.xml" type="application/atom+xml;profile=opds-catalog;kind=acquisition"/>
{chr(10).join(entradas)}
</feed>
"""


def gerar_index(edicoes, leituras):
    itens = []
    for data, arqs in edicoes.items():
        d = dt.date.fromisoformat(data)
        links = " · ".join(
            f'<a href="{BASE_URL}edicoes/{arqs[e].name}">{e.upper()}</a>'
            for e in ("epub", "pdf") if e in arqs
        )
        itens.append(f"<li>{html.escape(por_extenso(d))} — {links}</li>")
    secao_leituras = ""
    if leituras:
        lis = "\n".join(
            f'<li><a href="{BASE_URL}leituras/{arq.name}">{html.escape(titulo)}</a></li>'
            for arq, titulo in leituras
        )
        secao_leituras = f"<h2>Leituras</h2>\n<ul>\n{lis}\n</ul>\n"
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>Primário</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{font-family:Georgia,serif;max-width:40em;margin:2em auto;padding:0 1em}}
h1{{border-top:3px solid #000;border-bottom:1px solid #000;text-align:center}}
li{{margin:.4em 0}}a{{color:#000}}</style></head>
<body>
<h1>Primário</h1>
<p><em>Finanças públicas, mercados e o resto que importa.</em></p>
<p>Catálogo OPDS para o KOReader: <code>{BASE_URL}opds.xml</code></p>
<ul>
{chr(10).join(itens)}
</ul>
{secao_leituras}</body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manter", type=int, default=14,
                    help="quantas edições manter no catálogo (padrão: 14)")
    args = ap.parse_args()
    EDICOES.mkdir(exist_ok=True)
    edicoes = podar(listar_edicoes(), args.manter)
    leituras = listar_leituras()
    agora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).isoformat(timespec="seconds")
    (RAIZ / "opds.xml").write_text(gerar_opds(edicoes, leituras, agora), encoding="utf-8")
    (RAIZ / "index.html").write_text(gerar_index(edicoes, leituras), encoding="utf-8")
    print(f"{len(edicoes)} edição(ões) no catálogo: {', '.join(edicoes) or 'nenhuma'}")
    print(f"{len(leituras)} leitura(s) avulsa(s)")


if __name__ == "__main__":
    main()
