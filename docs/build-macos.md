# Build macOS — PDF Watermark Remover.app

Ce guide explique comment générer un fichier `.app` autonome pour macOS,
distribuable sans nécessiter Python ni aucune dépendance installée.

---

## Prérequis

- macOS 11+ (Big Sur ou supérieur)
- Python 3.9+ (`python3 --version`)
- Toutes les dépendances du projet installées

```bash
pip install pikepdf PyQt5 pymupdf pyinstaller
```

---

## Étapes

### 1. Se placer dans le dossier du projet

```bash
cd /chemin/vers/pdf-watermark-remover
```

### 2. (Optionnel) Ajouter une icône

Placez votre icône au format `.icns` dans `docs/icon.icns`.

> **Créer une icône `.icns` depuis un PNG :**
> ```bash
> mkdir icon.iconset
> sips -z 1024 1024 icon.png --out icon.iconset/icon_512x2.png
> sips -z 512  512  icon.png --out icon.iconset/icon_512.png
> sips -z 256  256  icon.png --out icon.iconset/icon_256.png
> sips -z 128  128  icon.png --out icon.iconset/icon_128.png
> iconutil -c icns icon.iconset -o docs/icon.icns
> ```

Si vous n'avez pas d'icône, éditez `main.spec` et retirez la ligne `icon=`.

### 3. Lancer le build

```bash
pyinstaller main.spec
```

Le build prend 1 à 3 minutes. PyInstaller affiche sa progression.

### 4. Résultat

```
dist/
└── PDF Watermark Remover.app    ← application autonome
```

Double-cliquez sur `PDF Watermark Remover.app` pour la lancer,
ou copiez-la dans `/Applications`.

---

## Problèmes courants

### "PDF Watermark Remover.app" est endommagé

macOS bloque les applications non signées téléchargées depuis internet.
Pour les contourner lors du développement :

```bash
xattr -cr "dist/PDF Watermark Remover.app"
```

### L'app ne s'ouvre pas (rebond dans le Dock)

Lancez depuis le terminal pour voir l'erreur :

```bash
"dist/PDF Watermark Remover.app/Contents/MacOS/PDF Watermark Remover"
```

### Module introuvable au démarrage

Ajoutez le module manquant dans `hiddenimports` dans `main.spec`, puis relancez :

```bash
pyinstaller main.spec
```

### Rebuild propre

Si le build précédent est corrompu :

```bash
rm -rf build/ dist/
pyinstaller main.spec
```

---

## Distribution

Pour distribuer l'app :

1. **Zip simple** (sans signature) :
   ```bash
   cd dist
   zip -r "PDF Watermark Remover.zip" "PDF Watermark Remover.app"
   ```

2. **DMG** (installation "glisser vers Applications") :
   ```bash
   hdiutil create -volname "PDF Watermark Remover" \
     -srcfolder "dist/PDF Watermark Remover.app" \
     -ov -format UDZO \
     "dist/PDF Watermark Remover.dmg"
   ```

3. **Signature Apple** (pour distribution publique sans warning) :
   Nécessite un compte Apple Developer ($99/an).
   ```bash
   codesign --deep --force --verify --verbose \
     --sign "Developer ID Application: Votre Nom (XXXXXXXXXX)" \
     "dist/PDF Watermark Remover.app"
   xcrun notarytool submit "dist/PDF Watermark Remover.dmg" \
     --apple-id "votre@email.com" --team-id "XXXXXXXXXX" --wait
   ```
