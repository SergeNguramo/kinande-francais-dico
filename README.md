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

La séparation entre exemples et traductions repose sur la typographie du livre : en cas de doute,
le champ `article` fait foi.

Les appendices (expressions, noms, plantes médicinales, notes sur le konzo) ne sont pas extraits.
