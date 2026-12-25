#!/usr/bin/env python3
"""Construit le site web protégé par mot de passe : donnees/site/ et donnees/site-web.zip.

Usage : python3 scripts/construire_web.py [dossier_des_donnees]
Dépendance : cryptography. Lancer construire_app.py avant.

Le mot de passe est créé au premier lancement dans donnees/acces-site.json, puis réutilisé.
"""
import gzip
import hashlib
import json
import os
import secrets
import shutil
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

APP = Path(__file__).resolve().parent.parent / "app"
ITERATIONS = 600_000  # même valeur que dans app/web/porte.js
TETE = """<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#e8ae1f">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icone-192.png">
<link rel="apple-touch-icon" href="icone-apple.png">
</head>"""


def acces(d):
    f = d / "acces-site.json"
    if not f.exists():
        alphabet = "abcdefghjkmnpqrstuvwxyz23456789"  # sans caractères ambigus
        mdp = "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(4))
        f.touch(mode=0o600)
        f.write_text(json.dumps({"mot_de_passe": mdp, "sel": secrets.token_hex(16)}, indent=1))
    a = json.loads(f.read_text())
    return a["mot_de_passe"], bytes.fromhex(a["sel"])


def main():
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "donnees")
    site = d / "site"
    if site.exists():
        shutil.rmtree(site)
    site.mkdir()

    mdp, sel = acces(d)
    normal = "".join(c for c in mdp.lower() if c.isascii() and c.isalnum())
    cle = hashlib.pbkdf2_hmac("sha256", normal.encode(), sel, ITERATIONS, 32)
    iv = os.urandom(12)
    clair = gzip.compress((d / "app" / "donnees.json").read_bytes(), 9)
    (site / "donnees.bin").write_bytes(sel + iv + AESGCM(cle).encrypt(iv, clair, None))

    page = (APP / "index.html").read_text(encoding="utf-8")
    ancre = '<script id="donnees" type="application/json"></script>'
    assert ancre in page and "</head>" in page
    page = page.replace("</head>", TETE, 1).replace(ancre, ancre + '\n<script src="porte.js"></script>', 1)
    (site / "index.html").write_text(page, encoding="utf-8")
    for f in [*APP.glob("KinandeLecture-*"), *(APP / "web").iterdir()]:
        if f.name != "sw.js":
            shutil.copy(f, site / f.name)
    (site / "robots.txt").write_text("User-agent: *\nDisallow: /\n")

    fichiers = sorted(f.name for f in site.iterdir() if f.name != "robots.txt")
    version = hashlib.sha256(b"".join((site / f).read_bytes() for f in fichiers)).hexdigest()[:12]
    sw = (APP / "web" / "sw.js").read_text(encoding="utf-8")
    liste = ["./" if f == "index.html" else f for f in fichiers]
    (site / "sw.js").write_text(sw.replace("@@VERSION@@", version).replace("@@FICHIERS@@", json.dumps(liste)),
                                encoding="utf-8")
    shutil.make_archive(str(d / "site-web"), "zip", site)
    print("Site :", site, "- mot de passe :", mdp)


if __name__ == "__main__":
    main()
