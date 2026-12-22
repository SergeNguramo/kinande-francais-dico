#!/usr/bin/env python3
"""Assemble l'application à partir de app/ et des données extraites.

Usage : python3 scripts/construire_app.py [dossier_des_donnees]
Produit, dans ce dossier :
  app/                        page + données séparées, à servir par un serveur web
  dictionnaire-hors-ligne.html  un seul fichier autonome, sans connexion
"""
import base64
import json
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "app"
POLICES = ["KinandeLecture-Regular.woff2", "KinandeLecture-Bold.woff2"]


def compact(a):
    o = {"id": a["id"], "m": a["kinande"], "f": a["francais"], "c": a["categorie"], "p": a["page"]}
    for court, v in (("cl", a["classe"]), ("rad", a["radical"]), ("v", a["variantes"]),
                     ("s", a["synonymes"]),
                     ("ex", [[e["kinande"], e["francais"]] for e in a["exemples"]])):
        if v:
            o[court] = v
    return o


def main():
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "donnees")
    dico = json.loads((d / "dictionnaire.json").read_text(encoding="utf-8"))
    index = json.loads((d / "index_francais_kinande.json").read_text(encoding="utf-8"))
    # Un tableau, un enregistrement par ligne : objets = articles, listes = index
    lignes = [compact(a) for a in dico] + [[i["francais"], i["categorie"], i["kinande"]] for i in index]
    data = "[\n" + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in lignes) + "\n]"

    sortie = d / "app"
    sortie.mkdir(exist_ok=True)
    (sortie / "donnees.json").write_text(data, encoding="utf-8")
    for f in ["index.html", "KinandeLecture-OFL.txt", *POLICES]:
        shutil.copy(SRC / f, sortie / f)

    page = (SRC / "index.html").read_text(encoding="utf-8")
    for f in POLICES:
        b64 = base64.b64encode((SRC / f).read_bytes()).decode()
        page = page.replace(f"url({f})", f"url(data:font/woff2;base64,{b64})")
    vide = '<script id="donnees" type="application/json">'
    assert vide in page
    page = page.replace(vide, vide + data.replace("<", "\\u003c"))
    (d / "dictionnaire-hors-ligne.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
