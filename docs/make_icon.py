"""
Génère l'icône de l'application (docs/icon.png → docs/icon.icns).
Nécessite Pillow : pip install Pillow
"""
from PIL import Image, ImageDraw, ImageFont
import math, os

SIZE = 1024
out_png  = os.path.join(os.path.dirname(__file__), "icon.png")
iconset  = os.path.join(os.path.dirname(__file__), "icon.iconset")
out_icns = os.path.join(os.path.dirname(__file__), "icon.icns")


def make_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size

    # ── Fond arrondi rouge ────────────────────────────────────────────────────
    r = s * 0.18
    d.rounded_rectangle([0, 0, s, s], radius=r,
                        fill=(220, 40, 40, 255))

    # ── Corps du document PDF (blanc) ─────────────────────────────────────────
    m  = s * 0.14           # marge
    pw = s * 0.58           # largeur page
    ph = s * 0.70           # hauteur page
    px = (s - pw) / 2
    py = s * 0.16
    corner = s * 0.10       # coin corné

    # Corps principal (sans le coin)
    d.polygon([
        (px + corner, py),
        (px + pw,     py),
        (px + pw,     py + ph),
        (px,          py + ph),
        (px,          py + corner),
    ], fill=(255, 255, 255, 255))

    # Triangle coin corné (gris clair)
    d.polygon([
        (px,          py + corner),
        (px + corner, py),
        (px + corner, py + corner),
    ], fill=(200, 200, 200, 255))

    # ── Lignes simulant du texte ───────────────────────────────────────────────
    lx1 = px + s * 0.08
    lx2 = px + pw - s * 0.06
    gray = (180, 180, 180, 255)
    lw = max(1, int(s * 0.025))
    for i, frac in enumerate([0.44, 0.52, 0.60]):
        ly = py + ph * frac
        # Dernière ligne plus courte
        end = lx2 if i < 2 else lx1 + (lx2 - lx1) * 0.55
        d.rounded_rectangle([lx1, ly - lw, end, ly + lw],
                            radius=lw, fill=gray)

    # ── Filigrane barré (texte en diagonale + barre rouge) ────────────────────
    # Zone du filigrane : centré sur la page
    wm_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm_layer)

    # Texte diagonal gris semi-transparent
    txt_size = int(s * 0.09)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", txt_size)
    except Exception:
        font = ImageFont.load_default()

    txt = "WATERMARK"
    # Mesure le texte
    bbox = wd.textbbox((0, 0), txt, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    cx = px + pw / 2 - tw / 2
    cy = py + ph / 2 - th / 2 + s * 0.03

    # Rotation via un calque temporaire
    txt_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    td.text((cx, cy), txt, font=font, fill=(150, 150, 150, 160))
    txt_layer = txt_layer.rotate(-25, center=(s/2, s/2))
    wm_layer = Image.alpha_composite(wm_layer, txt_layer)

    # Barre de suppression (rouge vif, diagonale)
    bar_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar_layer)
    bw = int(s * 0.055)
    bar_margin = s * 0.20
    # Ligne diagonale du coin bas-gauche vers haut-droite de la zone page
    bd.line([
        (px + bar_margin, py + ph - bar_margin * 0.3),
        (px + pw - bar_margin * 0.5, py + bar_margin * 0.8),
    ], fill=(255, 60, 60, 230), width=bw)
    bar_layer = bar_layer.rotate(-25, center=(s/2, s/2))

    img = Image.alpha_composite(img, wm_layer)
    img = Image.alpha_composite(img, bar_layer)

    return img


# ── Génération ────────────────────────────────────────────────────────────────

print("Génération de l'icône…")
icon_1024 = make_icon(SIZE)
icon_1024.save(out_png)
print(f"  PNG sauvegardé : {out_png}")

# Crée l'iconset avec toutes les tailles requises par macOS
os.makedirs(iconset, exist_ok=True)
sizes = [16, 32, 64, 128, 256, 512, 1024]
for sz in sizes:
    resized = icon_1024.resize((sz, sz), Image.LANCZOS)
    resized.save(os.path.join(iconset, f"icon_{sz}x{sz}.png"))
    if sz <= 512:
        resized2 = icon_1024.resize((sz * 2, sz * 2), Image.LANCZOS)
        resized2.save(os.path.join(iconset, f"icon_{sz}x{sz}@2x.png"))
print(f"  Iconset créé : {iconset}/")

# Conversion en .icns via iconutil (macOS uniquement)
import subprocess
result = subprocess.run(
    ["iconutil", "-c", "icns", iconset, "-o", out_icns],
    capture_output=True, text=True
)
if result.returncode == 0:
    print(f"  Icône .icns créée : {out_icns}")
else:
    print(f"  Erreur iconutil : {result.stderr}")
