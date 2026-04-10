# Build Windows — PDF Watermark Remover.exe

Ce guide explique comment générer un exécutable `.exe` autonome pour Windows,
distribuable sans nécessiter Python ni aucune dépendance installée.

---

## Prérequis

- Windows 10 ou 11 (64 bits)
- Python 3.9+ — télécharger sur [python.org](https://www.python.org/downloads/)
  > Lors de l'installation, cocher **"Add Python to PATH"**
- Toutes les dépendances du projet

```bat
pip install pikepdf PyQt5 pymupdf pyinstaller
```

---

## Étapes

### 1. Ouvrir un terminal dans le dossier du projet

Clic droit sur le dossier → **Ouvrir dans le Terminal** (ou PowerShell).

```bat
cd C:\chemin\vers\pdf-watermark-remover
```

### 2. (Optionnel) Ajouter une icône

Placez votre icône au format `.ico` dans `docs\icon.ico`.

> **Convertir un PNG en ICO :**
> ```bat
> pip install Pillow
> python -c "from PIL import Image; img=Image.open('icon.png'); img.save('docs/icon.ico', sizes=[(256,256),(128,128),(64,64),(32,32),(16,16)])"
> ```

Si vous n'avez pas d'icône, éditez `main.spec` et retirez la ligne `icon=`.

### 3. Lancer le build

```bat
pyinstaller main.spec
```

Le build prend 2 à 5 minutes selon la machine.

### 4. Résultat

```
dist\
└── PDF Watermark Remover\
    ├── PDF Watermark Remover.exe    ← exécutable principal
    ├── _internal\                   ← bibliothèques Qt, pikepdf, fitz…
    └── ...
```

Lancez `PDF Watermark Remover.exe` pour tester.

---

## Créer un installateur (optionnel)

Pour distribuer l'app proprement, créez un installateur avec **Inno Setup**
(gratuit) :

1. Télécharger et installer [Inno Setup](https://jrsoftware.org/isinfo.php)
2. Créer un fichier `installer.iss` :

```ini
[Setup]
AppName=PDF Watermark Remover
AppVersion=1.0.0
DefaultDirName={autopf}\PDF Watermark Remover
DefaultGroupName=PDF Watermark Remover
OutputBaseFilename=PDF_Watermark_Remover_Setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\PDF Watermark Remover\*"; \
        DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\PDF Watermark Remover"; \
      Filename: "{app}\PDF Watermark Remover.exe"
Name: "{commondesktop}\PDF Watermark Remover"; \
      Filename: "{app}\PDF Watermark Remover.exe"

[Run]
Filename: "{app}\PDF Watermark Remover.exe"; \
          Description: "Lancer l'application"; Flags: postinstall
```

3. Ouvrir `installer.iss` dans Inno Setup et cliquer **Compile**.
   → génère `Output\PDF_Watermark_Remover_Setup.exe`

---

## Problèmes courants

### Windows Defender bloque l'exécutable

Les exécutables non signés déclenchent SmartScreen au premier lancement.
Cliquer **"Informations complémentaires" → "Exécuter quand même"**.

Pour éviter ça en production : signer le `.exe` avec un certificat
Code Signing (environ 100–300 €/an chez Sectigo, DigiCert, etc.).

### Erreur "DLL not found" au lancement

```bat
pip install pyinstaller --upgrade
rm -Recurse -Force build, dist
pyinstaller main.spec
```

### Module introuvable au démarrage

Ajouter le module manquant dans `hiddenimports` dans `main.spec` :

```python
hiddenimports=[
    ...
    "nom_du_module_manquant",
],
```

Puis relancer `pyinstaller main.spec`.

### L'app se ferme immédiatement sans message

Remplacer temporairement `console=False` par `console=True` dans `main.spec`
pour voir les erreurs Python dans la fenêtre console.

### Rebuild propre

```bat
rmdir /s /q build dist
pyinstaller main.spec
```

---

## Notes importantes

- Le build **doit être effectué sur Windows** : PyInstaller ne fait pas de
  cross-compilation. Un build macOS ne produit pas de `.exe` et vice-versa.
- Le dossier `dist\PDF Watermark Remover\` est **autonome** :
  il peut être copié/zippé et distribué tel quel, sans Python.
- La taille typique du dossier est de 150 à 300 Mo (Qt + pikepdf + fitz).
