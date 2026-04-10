# PDF Watermark Remover

Supprime les filigranes vectoriels des PDF générés par des outils comme **Caneco BT**.
Ces filigranes sont de purs dessins vectoriels (courbes de Bézier) insérés au début du flux de contenu de chaque page — ils ne contiennent pas de texte PDF et ne peuvent donc pas être détectés par un simple `grep`.

---

## Fonctionnalités

- **Détection automatique** au chargement du fichier
- **Sélection des filigranes** à supprimer (cases à cocher, tous sélectionnés par défaut)
- **Aperçu avant/après** côte à côte pour vérifier le résultat
- **Sélection des pages** à traiter (plages : `1-5, 10, 20-39`)
- **Choix du dossier de sortie** (créé automatiquement si inexistant)
- **Barre de progression** en temps réel (`page X / N`)
- **Taille avant/après** affichée après le nettoyage
- **PDF protégés par mot de passe** supportés
- **Plusieurs filigranes par page** gérés
- Interface non bloquante (traitement en arrière-plan)

---

## Installation

### Prérequis

- Python 3.9+
- Les dépendances suivantes :

```bash
pip install pikepdf PyQt5 pymupdf
```

| Paquet    | Rôle                                          |
|-----------|-----------------------------------------------|
| `pikepdf` | Lecture/écriture PDF et manipulation des flux |
| `PyQt5`   | Interface graphique                           |
| `pymupdf` | Rendu des pages pour l'aperçu et les miniatures |

---

## Utilisation

### Interface graphique

```bash
python3 main.py
# ou
python3 gui.py  # alias conservé pour compatibilité
```

1. Glissez-déposez un PDF ou cliquez **Choisir un fichier PDF**
2. Les filigranes détectés s'affichent avec une miniature (coches toutes activées par défaut)
3. Décochez les filigranes à **conserver**
4. Ajustez les pages à traiter et le dossier de sortie si besoin
5. Cliquez **Aperçu avant/après** pour vérifier (optionnel)
6. Cliquez **Nettoyer le PDF**

Le fichier nettoyé est enregistré sous `<nom>_clean.pdf`.

### Ligne de commande

```bash
python3 remove_watermark.py input.pdf
# → génère input_clean.pdf

python3 remove_watermark.py input.pdf output.pdf

# Mode silencieux
python3 remove_watermark.py input.pdf --quiet

# Prévisualiser la page 3 après nettoyage (nécessite pymupdf)
python3 remove_watermark.py input.pdf --preview 3
```

---

## Architecture

```
pdf-watermark-remover/
│
├── main.py                  Point d'entrée GUI
├── remove_watermark.py      Point d'entrée CLI
├── gui.py                   Alias de main.py (compatibilité)
│
├── watermark/               Logique métier — sans dépendance Qt
│   ├── __init__.py          Re-exports publics
│   ├── core.py              Constantes et helpers bas niveau
│   ├── api.py               Fonctions publiques
│   └── cli.py               Interface ligne de commande (argparse)
│
└── app/                     Interface graphique Qt
    ├── utils.py             Helpers : formatage taille, plages de pages
    ├── workers.py           Threads (DetectionWorker, CleanWorker, PreviewWorker)
    ├── dialogs.py           Fenêtre d'aperçu avant/après
    └── window.py            Fenêtre principale (PDFDropWidget)
```

Le package `watermark/` est indépendant de Qt et peut être utilisé seul
(scripts, tests, intégration dans d'autres outils).

---

## Comment fonctionne la détection

Les filigranes ciblés suivent un schéma précis dans le flux de contenu PDF :

1. Le flux commence par `q\n` (save graphics state)
2. Il contient une couleur grise (`0.75 0.75 0.75 rg`)
3. Il se termine par `f\nQ\nQ\n` (fill + restore state × 2)

L'algorithme :
1. Vérifie que le flux commence par `q\n`
2. Cherche le marqueur de fin `f\nQ\nQ\n`
3. Vérifie la présence d'une couleur grise dans le bloc
4. Supprime tout ce qui précède le marqueur
5. **Boucle** pour gérer plusieurs filigranes superposés sur la même page

Si le filigrane ne contient pas d'opérateur texte (`Tj`/`TJ`), il est classé
comme `(filigrane visuel)` et une miniature de la page est affichée à la place
d'un libellé textuel.

---

## Build — créer un exécutable

| Plateforme | Guide | Résultat |
|------------|-------|----------|
| macOS | [docs/build-macos.md](docs/build-macos.md) | `PDF Watermark Remover.app` |
| Windows | [docs/build-windows.md](docs/build-windows.md) | `PDF Watermark Remover.exe` |

Commande commune (depuis le dossier du projet) :

```bash
pip install pyinstaller
pyinstaller main.spec
```

---

## Limites connues

- Ne détecte que les filigranes correspondant au schéma Caneco BT (bloc `q…f\nQ\nQ\n` avec couleur grise). D'autres types de filigranes (images raster, annotations, calques) ne sont pas pris en charge.
- L'OCR du texte vectoriel n'est pas implémenté : les filigranes purement graphiques sont affichés avec une miniature mais sans libellé textuel.
