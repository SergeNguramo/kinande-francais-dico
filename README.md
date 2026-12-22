# Dictionnaire kinande-français

Outil qui convertit le PDF du *Dictionnaire kinande-français* en données structurées (CSV et JSON).

## Source et droits

Kambale Kavutirwaki et Ngessimo M. Mutaka, *Dictionnaire kinande-français avec index français-kinande*,
préface de Claire Grégoire, Musée royal de l'Afrique centrale, Tervuren (Belgique), 2012.
ISBN 978-9-4916-1501-6 — [africamuseum.be](https://www.africamuseum.be)

© Musée royal de l'Afrique centrale, 2012. Toute reproduction à fin autre que privée ou éducative est
interdite sans l'autorisation écrite préalable du Service des Publications du Musée. **Ni le PDF ni les
données extraites ne figurent donc dans ce dépôt.** La licence MIT couvre uniquement le code.

## Utilisation

```bash
pip install pdfplumber
python3 scripts/extraire.py dictionnaire.pdf donnees
```

Fichiers produits dans `donnees/` (ignoré par git) :

| Fichier | Contenu |
|---|---|
| `dictionnaire.csv`, `.json` | les articles kinande-français |
| `index_francais_kinande.csv`, `.json` | l'index français-kinande |
| `index_a_verifier.csv` | mots de l'index sans article correspondant |
| `SOURCE.txt` | la référence à conserver avec les données |

Les CSV utilisent `;` et s'ouvrent directement dans Excel. Dans `dictionnaire.csv`, les exemples multiples
sont séparés par ` | `, dans le même ordre en kinande et en français. La colonne `recherche` contient le mot
sans tons ni cédilles. `page` est la page imprimée du livre. Le JSON garde en plus le texte complet de
chaque article (`article`).

## Application

```bash
python3 scripts/construire_app.py donnees
```

Produit `donnees/dictionnaire-hors-ligne.html`, un seul fichier à ouvrir dans un navigateur sans connexion,
et `donnees/app/`, la même page à servir par un serveur web. Les deux contiennent le texte du dictionnaire :
elles ne doivent pas être publiées sans l'autorisation du Musée. Le code de la page est dans `app/index.html`.

### Site web protégé

```bash
pip install cryptography
python3 scripts/construire_web.py donnees
```

Produit `donnees/site-web.zip`, à extraire sur n'importe quel hébergement **https**. Les données y sont chiffrées
(AES-256-GCM) et s'ouvrent avec le mot de passe créé dans `donnees/acces-site.json`. Après la première visite,
le site fonctionne sans connexion et peut être ajouté à l'écran d'accueil.

### Android

```bash
sudo apt install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk
scripts/construire_apk.sh 1     # numéro de version, à augmenter à chaque mise à jour
adb install -r donnees/dictionnaire-kinande.apk
```

Le script fonctionne sous Ubuntu (ou WSL sous Windows). L'application marche sans connexion et ne demande
aucune autorisation (Android 5.0 ou plus récent). La clé de signature est créée dans `donnees/signature/` :
gardez-en une copie privée, car elle est indispensable pour mettre à jour l'application déjà installée.

La police « Kinande Lecture » est une version réduite d'Andika (SIL International), sous licence SIL OFL 1.1
(`app/KinandeLecture-OFL.txt`).

## Limites

La séparation entre exemples et traductions repose sur la typographie du livre : en cas de doute,
le champ `article` fait foi.

Les appendices (expressions, noms, plantes médicinales, notes sur le konzo) ne sont pas extraits.
