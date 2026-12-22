#!/usr/bin/env python3
"""Convertit le PDF du Dictionnaire kinande-français (MRAC, 2012) en CSV et JSON.

Usage : python3 scripts/extraire.py dictionnaire.pdf [dossier_de_sortie]
Dépendance : pdfplumber
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata
from multiprocessing import Pool

import pdfplumber

DICO = range(38, 214)    # pages PDF du dictionnaire (p. 1-176 du livre)
INDEX = range(214, 309)  # pages PDF de l'index français-kinande
DECALAGE = 37            # page PDF - page imprimée
TOTAL_DICO, TOTAL_INDEX = 7156, 3711  # totaux imprimés dans le livre
ACCENTS = "\u0327\u0301\u0302\u030c"  # signes combinants présents dans le PDF

SOURCE = """Données extraites de :
Kambale Kavutirwaki et Ngessimo M. Mutaka, Dictionnaire kinande-français avec index
français-kinande, préface de Claire Grégoire, Musée royal de l'Afrique centrale,
Tervuren (Belgique), 2012. ISBN 978-9-4916-1501-6. www.africamuseum.be

© Musée royal de l'Afrique centrale, 2012. Toute reproduction à fin autre que privée ou
éducative est interdite sans l'autorisation écrite préalable du Service des Publications.
"""

CAT = re.compile(r"(n|v|adv|adj|pron|interj|pref|préf|idéophone)\b")
# Mots après lesquels un terme en gras fait partie de la phrase française
# (« appelé aussi X ») et n'ouvre pas un exemple.
LIAISON = re.compile(
    r"(?:^|[\s(’'‘])(le|la|les|l|un|une|de|du|des|d|que|qu|et|ou|à|au|aux|en|avec|par|"
    r"pour|mot|verbe|terme|dit|voir|cf\.?|racine|préfixe|comme|son|sa|ses|dans|sur|est|"
    r"sont|appel\w+|nomm\w+|aussi|signifie|contraire|chez|utilise|pluriel,?|singulier,?|"
    r"nuque,|gorge,|:|\(|‘|«)\s*$", re.I)
SUITE = re.compile(r"\s*([.,;:)’»]|est\b)")


def lire_pages(args):
    pdf_path, pages = args
    res = {}
    with pdfplumber.open(pdf_path) as pdf:
        for n in pages:
            page = pdf.pages[n - 1]
            res[n] = [(c["text"], c["fontname"].split("+")[-1], c["size"],
                       c["x0"], c["matrix"][5]) for c in page.chars]
            page.close()
    return res


def style(police):
    gras, ital = "Bold" in police, "Italic" in police
    return "B" if gras else "I" if ital else "R"


def lignes(chars):
    """Regroupe les caractères en lignes : (x, y, [(car, style, taille)])."""
    res, x, y = [], None, None
    for t, police, taille, x0, yy in chars:
        if t in ACCENTS and res:
            res[-1][2].append((t,) + res[-1][2][-1][1:])
            continue
        if y is None or abs(yy - y) > 3 or x0 < x - 40:
            res.append((x0, yy, []))
            y = yy
        res[-1][2].append((t, style(police), taille))
        x = x0
    for x0, yy, cs in res:
        # vide, en-tête de page, ou titre de lettre
        if any(c[0].strip() for c in cs) and yy <= 740 and cs[0][2] <= 14:
            yield x0, yy, cs


def norm(t):
    return unicodedata.normalize("NFC", re.sub(" +", " ", t.replace("ı", "i")))


def propre(t):
    return re.sub(r"^[.)]\s+", "", re.sub(r"\s+", " ", t).strip())


def troncons(cs):
    """Fusionne les caractères consécutifs de même style."""
    r = []
    for t, st, taille in cs:
        k = "H" if taille > 11 else st
        if r and (t == " " or r[-1][0] == k):
            r[-1][1] += t
        else:
            r.append([k, t])
    return [[k, norm(t)] for k, t in r]


def articles(pages):
    arts = []
    for n in DICO:
        for x, _, cs in lignes(pages[n]):
            if "".join(c[0] for c in cs).startswith("nombre total"):
                continue
            while not cs[0][0].strip():
                cs = cs[1:]
            marge = 90 if x < 300 else 325
            if cs[0][2] > 11 and x < marge:
                arts.append((n - DECALAGE, []))
            c = arts[-1][1]
            while c and c[-1][0] == " ":
                c.pop()
            coupe = len(c) > 1 and c[-1][0] == "-" and c[-2][0].isalpha()
            if c and not coupe:
                c.append((" ",) + c[-1][1:])
            c += cs
    return [(p, troncons(c)) for p, c in arts]


def sortir_radical(runs):
    """Retire « (rad. ... ) » du début de runs et renvoie le radical."""
    if not (len(runs) > 1 and runs[0][1].strip() == "(" and runs[1][1].startswith("rad")):
        return ""
    runs.pop(0)
    rad = re.sub(r"^rad\s*[.:]?\s*", "", runs.pop(0)[1])
    while runs:
        k, t = runs[0]
        if k == "I" and CAT.match(t):
            break
        if k == "B" and "(-í̧n’lá" in t:  # p. 87 erî̧nâ : parenthèse jamais fermée
            rad, runs[0][1] = t.split(" (", 1)
            break
        niveau = rad.count("(") - rad.count(")")
        fin = None
        for i, ch in enumerate(t):
            niveau += (ch == "(") - (ch == ")")
            if niveau < 0:
                fin = i
                break
        if fin is None:
            rad += t
            runs.pop(0)
            continue
        rad += t[:fin]
        runs[0][1] = t[fin + 1:]
        if len(runs) > 1 and re.match(r"-L%", runs[1][1]) and not runs[0][1].strip():
            rad += " (-L%)"  # p. 29 ékyage : « -age H )-L%) »
            del runs[:2]
        elif re.match(r"\s*-L%", runs[0][1]):
            rad += " (-L%)"
            runs[0][1] = re.sub(r"^\s*-L%\)?", "", runs[0][1])
        break
    return propre(rad)


def analyser(page, runs):
    a = dict(kinande="", radical="", categorie="", classe="", variantes=[], synonymes=[],
             francais="", exemples=[], page=page, remarque="", article="")
    a["article"] = "".join(t for _, t in runs).strip()
    runs = [list(r) for r in runs]
    a["kinande"] = runs.pop(0)[1].strip()
    a["radical"] = sortir_radical(runs)

    # Étiquettes collées : « n. 14, 6 Var. : » -> catégorie puis « Var. : »
    decoupe = []
    for k, t in runs:
        m = re.match(r"(.+?)\s*((?:Var|Syn)\b.*)$", t, re.I) if k == "I" and CAT.match(t) else None
        decoupe += [["I", m[1]], ["I", m[2]]] if m else [[k, t]]

    segs, liste, cat = [], None, ""
    for k, t in decoupe:
        s = t.strip()
        if not s:
            continue
        if k == "I" and re.match(r"(Var|Syn)\b", s, re.I):
            liste = "variantes" if s[0] in "Vv" else "synonymes"
            continue
        if liste:
            if s in (":", ".", ". :", ",", ";", "ou", "et"):
                continue
            if k == "R" and s == "z":  # p. 46 : « esyonzugúndo » coupé en 3 polices
                a[liste][-1] += s
                continue
            if k == "B":
                if a[liste] and a[liste][-1].endswith("z"):
                    a[liste][-1] += s
                else:
                    a[liste] += [v for v in re.split(r"\s*[,;]\s*", s) if v]
                continue
            liste = None
        if s == ")" and not segs:  # parenthèse en trop après le radical
            continue
        if not cat and not segs:
            if k == "I" and CAT.match(s) and len(s) < 30:
                cat = s
                continue
            m = re.match(r"((?:n|pron)\. \d+(?:/\d+)?) (.*)", s.lstrip(") ")) if k == "R" else None
            if m:
                cat, t = m[1], m[2] + " "
        if segs and segs[-1][0] == k:
            segs[-1][1] += t
        else:
            segs.append([k, t])

    ex = None
    for i, (k, t) in enumerate(segs):
        if k == "B":
            avant = ex["francais"] if ex else a["francais"]
            apres = segs[i + 1][1] if i + 1 < len(segs) else ""
            if not (avant and (LIAISON.search(avant) or SUITE.match(apres))):
                ex = {"kinande": t.strip(), "francais": ""}
                a["exemples"].append(ex)
                continue
        if ex:
            ex["francais"] += t
        else:
            a["francais"] += t
    a["francais"] = propre(a["francais"])
    if cat == "v" and a["francais"].startswith("trans. "):  # p. 116 eriyungúla
        cat, a["francais"] = "v. trans.", a["francais"][len("trans. "):]
    for e in a["exemples"]:
        e["francais"] = propre(e["francais"])

    m = re.match(r"(v)\b[\s.]*(trans|intr|pron)?|([a-zé]+)", cat)
    if m:
        noms = {"n": "nom", "adv": "adverbe", "adj": "adjectif", "pron": "pronom",
                "interj": "interjection", "pref": "préfixe"}
        if m[1]:
            a["categorie"] = "verbe" + {"trans": " transitif", "intr": " intransitif",
                                        "pron": " pronominal"}.get(m[2], "")
            if "trans" in cat and "intr" in cat.replace("trans", ""):
                a["categorie"] = "verbe transitif, intransitif"
        else:
            a["categorie"] = noms.get(m[3], m[3])
        c = re.search(r"\d.*", cat)
        a["classe"] = c[0].rstrip("./ ") if c else ""
    rem = []
    if not a["francais"]:
        rem.append("sans traduction")
    if any(not e["francais"] for e in a["exemples"]):
        rem.append("exemple sans traduction")
    a["remarque"] = " ; ".join(rem)
    return a


def index_francais(pages):
    res, fr, cat = [], "", ""
    attente = False  # mot français sans équivalent lu pour l'instant
    for n in INDEX:
        for _, _, cs in lignes(pages[n]):
            runs = [[k, t.strip()] for k, t in troncons(cs) if t.strip()]
            if runs[0][1].startswith("nombre total"):
                continue
            nouveau = True
            for k, t in runs:
                if k in "IR" and re.fullmatch(r"[.]", t):
                    continue
                if k == "B":
                    # « — » seul remplace la catégorie ; en début de ligne, le mot
                    # français est celui de la ligne précédente.
                    if not cat or fr == "—":
                        m = re.fullmatch(r"(.+?) (n|v|préf)\.?", fr)
                        if m:
                            fr, cat = m[1], m[2] + "."
                        fr = re.sub(r" ?—$", "", fr) if not cat else fr
                        fr = fr or res[-1]["francais"]
                    res.append(dict(francais=fr, categorie=cat, kinande=t.strip(" ."),
                                    page=n - DECALAGE))
                    nouveau, attente = True, False
                elif k == "I" and CAT.match(t):
                    cat = t if t.endswith(".") else t + "."
                else:
                    if nouveau and not attente:
                        fr, cat = t, ""
                    else:
                        fr += ("" if fr.endswith("’") or t == ")" else " ") + t
                    nouveau, attente = False, True
    return res


def cle(t):
    """Clé de recherche : sans tons, sans cédilles, en minuscules."""
    d = unicodedata.normalize("NFD", t.replace("’", "'"))
    return "".join(c for c in d if not unicodedata.combining(c)).lower()


def ecrire_csv(chemin, champs, lignes_):
    # « ; » et BOM : s'ouvre directement dans Excel en français.
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, champs, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes_)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pdf, sortie = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "donnees"
    os.makedirs(sortie, exist_ok=True)
    nums = [*DICO, *INDEX]
    pages = {}
    with Pool() as pool:
        for r in pool.imap_unordered(lire_pages, [(pdf, nums[i:i + 8]) for i in range(0, len(nums), 8)]):
            pages.update(r)

    dico = [{"id": i, **analyser(p, r)} for i, (p, r) in enumerate(articles(pages), 1)]
    for a in dico:
        a["recherche"] = cle(a["kinande"])
    index = index_francais(pages)

    for nom, data in (("dictionnaire", dico), ("index_francais_kinande", index)):
        with open(os.path.join(sortie, nom + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    ecrire_csv(os.path.join(sortie, "dictionnaire.csv"),
               ["id", "kinande", "francais", "categorie", "classe", "radical", "variantes",
                "synonymes", "exemple_kinande", "exemple_francais", "remarque", "page", "recherche"],
               [{**a, "variantes": " ; ".join(a["variantes"]), "synonymes": " ; ".join(a["synonymes"]),
                 "exemple_kinande": " | ".join(e["kinande"] for e in a["exemples"]),
                 "exemple_francais": " | ".join(e["francais"] for e in a["exemples"])} for a in dico])
    ecrire_csv(os.path.join(sortie, "index_francais_kinande.csv"),
               ["francais", "categorie", "kinande", "page"], index)

    # Mots de l'index sans article correspondant, même en ignorant tons et cédilles
    connus = {cle(m) for a in dico
              for m in [a["kinande"], *re.split(r"\s*,\s*", a["kinande"]), *a["variantes"], *a["synonymes"]]}
    absents = [l for l in index if cle(l["kinande"]) not in connus]
    ecrire_csv(os.path.join(sortie, "index_a_verifier.csv"),
               ["francais", "categorie", "kinande", "page"], absents)
    with open(os.path.join(sortie, "SOURCE.txt"), "w", encoding="utf-8") as f:
        f.write(SOURCE)

    vedettes = collections.Counter(a["kinande"] for a in dico)
    print(f"Articles : {len(dico)} (le livre annonce {TOTAL_DICO})")
    print(f"Index : {len(index)} lignes, {len({(l['francais']) for l in index})} mots français "
          f"(le livre annonce {TOTAL_INDEX})")
    print("Mots de l'index sans article :", len(absents))
    print("Exemples :", sum(len(a["exemples"]) for a in dico))
    print("Graphies partagées par plusieurs articles :", sum(v > 1 for v in vedettes.values()))
    print("Remarques :", dict(collections.Counter(a["remarque"] for a in dico if a["remarque"])))


if __name__ == "__main__":
    main()
