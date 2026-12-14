"""
Gera os dados que o front consome em static/data/v2/.

Entradas
  scripts/raw-data/escolas.csv          (INEP, ~212 mil escolas)
  scripts/raw-data/geojson/<Estado>.json (contornos municipais por UF)

Saídas (static/data/v2/)
  resumo.json               totais do Brasil e de cada UF, por dependência
  estados.json              contorno dos 27 estados (dissolvido + simplificado)
  uf/<Estado>.json          municípios do estado: geometria simplificada + contagens
  busca.json                [id, nome, UF, total] de todos os municípios (busca global)
  escolas/<id_ibge>.json    lista de escolas de cada município (carregada sob demanda)

Geometria é simplificada com o mapshaper (topologia preservada, sem frestas entre
vizinhos). Requer `npm install` na raiz do projeto.

Uso:  cd scripts && python data.py
"""

import csv
import json
import os
import shutil
import subprocess
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW_CSV = os.path.join(HERE, "raw-data", "escolas.csv")
BOUNDARIES_DIR = os.path.join(HERE, "raw-data", "geojson")
OUT = os.path.join(ROOT, "static", "data", "v2")

# UF -> (arquivo, nome com acento, código IBGE)
UFS = {
    "AC": ("Acre", "Acre", "12"), "AL": ("Alagoas", "Alagoas", "27"),
    "AP": ("Amapa", "Amapá", "16"), "AM": ("Amazonas", "Amazonas", "13"),
    "BA": ("Bahia", "Bahia", "29"), "CE": ("Ceara", "Ceará", "23"),
    "DF": ("DistritoFederal", "Distrito Federal", "53"),
    "ES": ("EspiritoSanto", "Espírito Santo", "32"), "GO": ("Goias", "Goiás", "52"),
    "MA": ("Maranhao", "Maranhão", "21"), "MT": ("MatoGrosso", "Mato Grosso", "51"),
    "MS": ("MatoGrossoDoSul", "Mato Grosso do Sul", "50"),
    "MG": ("MinasGerais", "Minas Gerais", "31"), "PA": ("Para", "Pará", "15"),
    "PB": ("Paraiba", "Paraíba", "25"), "PR": ("Parana", "Paraná", "41"),
    "PE": ("Pernambuco", "Pernambuco", "26"), "PI": ("Piaui", "Piauí", "22"),
    "RJ": ("RioDeJaneiro", "Rio de Janeiro", "33"),
    "RN": ("RioGrandeDoNorte", "Rio Grande do Norte", "24"),
    "RS": ("RioGrandeDoSul", "Rio Grande do Sul", "43"),
    "RO": ("Rondonia", "Rondônia", "11"), "RR": ("Roraima", "Roraima", "14"),
    "SC": ("SantaCatarina", "Santa Catarina", "42"), "SP": ("SaoPaulo", "São Paulo", "35"),
    "SE": ("Sergipe", "Sergipe", "28"), "TO": ("Tocantins", "Tocantins", "17"),
}

DEPENDENCIAS = ["Municipal", "Estadual", "Federal", "Privada"]

# Nomes que diferem entre o CSV do INEP e os contornos do IBGE
# ((UF, nome normalizado no contorno IBGE) -> nome normalizado no CSV)
ALIASES = {
    ("PA", "SANTA ISABEL DO PARA"): "SANTA IZABEL DO PARA",
    ("RR", "SAO LUIZ"): "SAO LUIZ DO ANAUA", ("PA", "ELDORADO DOS CARAJAS"): "ELDORADO DO CARAJAS",
    ("TO", "SAO VALERIO DA NATIVIDADE"): "SAO VALERIO", ("TO", "FORTALEZA DO TABOCAO"): "TABOCAO",
    ("CE", "ITAPAGE"): "ITAPAJE", ("RN", "ACU"): "ASSU", ("RN", "ARES"): "AREZ",
    ("RN", "AUGUSTO SEVERO"): "CAMPO GRANDE", ("RN", "PRESIDENTE JUSCELINO"): "SERRA CAIADA",
    ("PB", "SANTAREM"): "JOCA CLAUDINO", ("PB", "SERIDO"): "SAO VICENTE DO SERIDO", ("PB", "CAMPO DE SANTANA"): "TACIMA",
    ("PE", "IGUARACI"): "IGUARACY", ("PE", "BELEM DE SAO FRANCISCO"): "BELEM DO SAO FRANCISCO",
    ("PE", "LAGOA DO ITAENGA"): "LAGOA DE ITAENGA", ("SE", "GRACHO CARDOSO"): "GRACCHO CARDOSO",
    ("SE", "AMPARO DE SAO FRANCISCO"): "AMPARO DO SAO FRANCISCO",
    ("BA", "MUQUEM DE SAO FRANCISCO"): "MUQUEM DO SAO FRANCISCO", ("BA", "SANTA TERESINHA"): "SANTA TEREZINHA",
    ("MG", "BRASOPOLIS"): "BRAZOPOLIS", ("MG", "BARAO DE MONTE ALTO"): "BARAO DO MONTE ALTO",
    ("MG", "SAO THOME DAS LETRAS"): "SAO TOME DAS LETRAS", ("MG", "DONA EUSEBIA"): "DONA EUZEBIA",
    ("SP", "MOJI MIRIM"): "MOGI MIRIM", ("SP", "EMBU"): "EMBU DAS ARTES",
    ("SP", "SAO LUIS DO PARAITINGA"): "SAO LUIZ DO PARAITINGA", ("SP", "FLORINIA"): "FLORINEA",
    ("RS", "SANT ANA DO LIVRAMENTO"): "SANTANA DO LIVRAMENTO", ("RS", "SANTANA DO LIVRAMENTO"): "SANTANA DO LIVRAMENTO",
    ("MT", "SANTO ANTONIO DO LEVERGER"): "SANTO ANTONIO DE LEVERGER", ("MT", "POXOREO"): "POXOREU",
}
# Municípios criados depois da malha usada (Mojuí dos Campos, Balneário Rincão,
# Pescaria Brava, Pinto Bandeira, Paraíso das Águas, Nazária) não têm contorno próprio.


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.replace("'", "").replace("-", " ").replace("`", "")
    return " ".join(texto.upper().split())


def limpar(valor: str) -> str:
    v = (valor or "").strip()
    return "" if v.upper() in ("NÃO INFORMADO", "NAO INFORMADO") else v


def coord(valor: str):
    try:
        f = round(float(valor), 5)
        return f if f != 0 else None
    except (TypeError, ValueError):
        return None


def carregar_escolas():
    """Agrupa as escolas por (UF, município normalizado). Chaves curtas = arquivos menores."""
    grupos = {}
    # utf-8-sig: o CSV tem BOM, sem isso a 1ª coluna (Restrição) vinha vazia
    with open(RAW_CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            uf = row["UF"].strip()
            chave = (uf, normalizar(row["Município"]))
            dep = row.get("Dependência Administrativa", "").strip() or "Não informado"
            restricao = row.get("Restrição de Atendimento", "").strip()
            situacao = (
                "paralisada" if "PARALISADA" in restricao.upper()
                else "ativa"
            )
            loc_dif = limpar(row.get("Localidade Diferenciada", ""))
            if "NÃO ESTÁ" in loc_dif.upper():
                loc_dif = ""

            escola = {
                "n": row["Escola"].strip(),
                "i": row["Código INEP"].strip(),
                "d": dep,
                "s": situacao,
                "r": "" if "SEM RESTRIÇÃO" in restricao.upper() or situacao == "paralisada" else restricao.capitalize(),
                "l": row.get("Localização", "").strip(),
                "ld": loc_dif,
                "e": row.get("Endereço", "").strip(),
                "t": limpar(row.get("Telefone", "")),
                "p": limpar(row.get("Porte da Escola", "")),
                "et": limpar(row.get("Etapas e Modalidade de Ensino Oferecidas", "")),
                "o": limpar(row.get("Outras Ofertas Educacionais", "")),
                "cp": limpar(row.get("Categoria Escola Privada", "")),
                "cv": limpar(row.get("Conveniada Poder Público", "")),
                "rg": limpar(row.get("Regulamentação pelo Conselho de Educação", "")),
                "lat": coord(row.get("Latitude")),
                "lng": coord(row.get("Longitude")),
            }
            # remove campos vazios
            escola = {k: v for k, v in escola.items() if v not in ("", None)}
            grupos.setdefault(chave, []).append(escola)
    return grupos


def contar(escolas):
    dep = {d: 0 for d in DEPENDENCIAS}
    paralisadas = 0
    for e in escolas:
        dep[e["d"]] = dep.get(e["d"], 0) + 1
        if e["s"] == "paralisada":
            paralisadas += 1
    return {"total": len(escolas), "dep": dep, "paralisadas": paralisadas}


def mapshaper(*args):
    exe = os.path.join(ROOT, "node_modules", ".bin", "mapshaper")
    subprocess.run([exe, *args, "-quiet"], check=True)


def main():
    print("Lendo escolas.csv ...")
    grupos = carregar_escolas()
    print(f"  {sum(len(v) for v in grupos.values())} escolas em {len(grupos)} municípios\n")

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, "uf"))
    os.makedirs(os.path.join(OUT, "escolas"))

    busca = []
    resumo = {"brasil": {"total": 0, "dep": {d: 0 for d in DEPENDENCIAS}, "paralisadas": 0}, "ufs": {}}
    tmp = tempfile.mkdtemp()
    casados = set()

    for uf, (arquivo, nome, cod) in UFS.items():
        with open(os.path.join(BOUNDARIES_DIR, f"{arquivo}.json"), encoding="utf-8") as f:
            gj = json.load(f)

        feats = []
        for feat in gj["features"]:
            p = feat["properties"]
            nome_n = normalizar(p["name"])
            chave = (uf, ALIASES.get((uf, nome_n), nome_n))
            escolas = grupos.get(chave, [])
            if escolas:
                casados.add(chave)
            c = contar(escolas)
            escolas.sort(key=lambda e: (e["s"] != "ativa", e["n"]))
            with open(os.path.join(OUT, "escolas", f"{p['id']}.json"), "w", encoding="utf-8") as fo:
                json.dump(escolas, fo, ensure_ascii=False, separators=(",", ":"))

            feat["properties"] = {
                "id": int(p["id"]), "name": p["name"], "uf": uf,
                "total": c["total"], "paralisadas": c["paralisadas"],
                **{f"dep_{d}": c["dep"].get(d, 0) for d in DEPENDENCIAS},
            }
            feats.append(feat)
            busca.append([int(p["id"]), p["name"], uf, c["total"]])

        tot = {"total": 0, "dep": {d: 0 for d in DEPENDENCIAS}, "paralisadas": 0}
        for feat in feats:
            p = feat["properties"]
            tot["total"] += p["total"]
            tot["paralisadas"] += p["paralisadas"]
            for d in DEPENDENCIAS:
                tot["dep"][d] += p[f"dep_{d}"]
        resumo["ufs"][uf] = {"slug": arquivo, "nome": nome, "municipios": len(feats), **tot}
        for d in DEPENDENCIAS:
            resumo["brasil"]["dep"][d] += tot["dep"][d]
        resumo["brasil"]["total"] += tot["total"]
        resumo["brasil"]["paralisadas"] += tot["paralisadas"]

        src = os.path.join(tmp, f"{arquivo}.json")
        with open(src, "w", encoding="utf-8") as fo:
            json.dump({"type": "FeatureCollection", "features": feats}, fo, ensure_ascii=False)

        # municípios: simplificação com topologia preservada
        mapshaper(src, "-simplify", "weighted", "12%", "keep-shapes",
                  "-o", os.path.join(OUT, "uf", f"{arquivo}.json"),
                  "format=geojson", "precision=0.0001")

        # contorno do estado (para a visão Brasil)
        mapshaper(src, "-dissolve", "uf", "-o", os.path.join(tmp, f"_estado_{uf}.json"),
                  "format=geojson")

        sem = [f["properties"]["name"] for f in feats if f["properties"]["total"] == 0]
        print(f"[{uf}] {len(feats)} municípios, {tot['total']} escolas"
              + (f" — sem escolas casadas: {sem[:4]}" if sem else ""))

    # junta os 27 contornos e simplifica com topologia compartilhada
    estados_tmp = [os.path.join(tmp, f"_estado_{uf}.json") for uf in UFS]
    mapshaper("-i", *estados_tmp, "combine-files", "-merge-layers", "force",
              "-simplify", "weighted", "8%", "keep-shapes",
              "-o", os.path.join(tmp, "estados_raw.json"), "format=geojson", "precision=0.001")
    with open(os.path.join(tmp, "estados_raw.json"), encoding="utf-8") as f:
        estados = json.load(f)
    for feat in estados["features"]:
        uf = feat["properties"]["uf"]
        r = resumo["ufs"][uf]
        feat["properties"] = {
            "uf": uf, "nome": r["nome"], "slug": r["slug"], "total": r["total"],
            **{f"dep_{d}": r["dep"][d] for d in DEPENDENCIAS},
        }
    with open(os.path.join(OUT, "estados.json"), "w", encoding="utf-8") as fo:
        json.dump(estados, fo, ensure_ascii=False, separators=(",", ":"))

    busca.sort(key=lambda b: -b[3])
    with open(os.path.join(OUT, "busca.json"), "w", encoding="utf-8") as fo:
        json.dump(busca, fo, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(OUT, "resumo.json"), "w", encoding="utf-8") as fo:
        json.dump(resumo, fo, ensure_ascii=False, indent=1)

    orfas = [k for k in grupos if k not in casados]
    perdidas = sum(len(grupos[k]) for k in orfas)
    print(f"\nEscolas sem município correspondente: {perdidas} ({len(orfas)} nomes)")
    for k in orfas[:60]:
        print("  ", k, len(grupos[k]))
    shutil.rmtree(tmp)
    print(f"\nPronto: {OUT}")


if __name__ == "__main__":
    main()
