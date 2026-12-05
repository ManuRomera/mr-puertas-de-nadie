#!/usr/bin/env python3
"""Perspectiva de cada escena para MR- Dirección: horizonte (eye), escala (k) y puntos de suelo libres donde colocar figuras.
Modelo de Dirección: una persona de pie (1,75 m) con los pies en y mide (y − eye) × k del alto de la imagen.
Medido sobre cada fondo con objetos de tamaño conocido (puertas, mesas, barras, armarios). Coordenadas en fracciones de la imagen.
Uso: python3 tools/perspectiva.py [carpeta]  -> simula cada escena pegando figuras reales con esa fórmula (para revisar a ojo)."""
import sys
from pathlib import Path

# imagen: (eye, k, [(x, y_pies), ...])
PERSPECTIVA = {
    "00-portada-coleccionista": (0.45, 1.00, [(0.50, 0.80), (0.38, 0.85), (0.62, 0.85)]),
    "15-posada": (0.45, 1.20, [(0.55, 0.85), (0.42, 0.92), (0.68, 0.90)]),
    "01-seis-puertas": (0.42, 1.15, [(0.50, 0.85), (0.35, 0.90), (0.65, 0.90)]),
    "02-el-hueco": (0.40, 0.80, [(0.30, 0.85), (0.70, 0.80), (0.50, 0.95)]),
    "03-dormitorio-lia": (0.45, 1.20, [(0.48, 0.85), (0.62, 0.88), (0.75, 0.92)]),
    "04-taller": (0.42, 1.15, [(0.30, 0.92), (0.70, 0.92), (0.50, 0.97)]),
    "05-cocina": (0.42, 1.10, [(0.30, 0.88), (0.70, 0.88), (0.50, 0.95)]),
    "06-salas-polvo": (0.40, 1.10, [(0.50, 0.75), (0.35, 0.85), (0.65, 0.90)]),
    "08-imprenta": (0.42, 1.15, [(0.60, 0.82), (0.75, 0.85), (0.45, 0.90)]),
    "09-gozne": (0.42, 1.10, [(0.40, 0.75), (0.60, 0.75), (0.50, 0.90)]),
    "11-sala-mesa": (0.40, 1.15, [(0.30, 0.85), (0.75, 0.85), (0.55, 0.95)]),
    "12-armeria": (0.42, 1.15, [(0.40, 0.82), (0.60, 0.82), (0.50, 0.92)]),
    "13-acertijo": (0.42, 1.15, [(0.40, 0.82), (0.60, 0.82), (0.50, 0.92)]),
    "14-lavanderia": (0.42, 1.15, [(0.40, 0.82), (0.60, 0.82), (0.50, 0.92)]),
}


# imagen: [(cuadrilátero del plano elevado en fracciones, ancho real en m, k del plano)]
PLANOS = {}


def stage(img):
    eye, k, anchors = PERSPECTIVA[img]
    st = {"method": "manual", "mode": "horizon", "eye": eye, "k": k, "fine": 1, "anchors": [list(a) for a in anchors]}
    if img in PLANOS: st["planes"] = [{"quad": q, "widthM": w, "k": pk} for q, w, pk in PLANOS[img]]
    return st


def alto(img, x, y):
    """Altura de una persona con los pies en (x, y), como Dirección (planeK)."""
    eye, k, _ = PERSPECTIVA[img]
    for q, _, pk in PLANOS.get(img, []):
        c = False
        for i in range(4):
            (xi, yi), (xj, yj) = q[i], q[i - 1]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        if c: k = pk
    return max(0.0, (y - eye) * k)


def simula(out, solo=None):
    from PIL import Image, ImageDraw
    R = Path(__file__).resolve().parent.parent
    figs = ["sabina", "damian", "nuno", "guardia", "teo"]
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for img, (eye, k, anchors) in PERSPECTIVA.items():
        if solo and img not in solo: continue
        bg = Image.open(R / "assets" / "escenas" / f"{img}.webp").convert("RGBA"); W, H = bg.size
        d = ImageDraw.Draw(bg); d.line([(0, eye * H), (W, eye * H)], fill=(0, 255, 255, 255), width=3)
        for i, (x, y) in enumerate(sorted(anchors, key=lambda a: a[1])):
            f = Image.open(R / "assets" / "actores" / "figuras" / f"{figs[i % len(figs)]}.webp").convert("RGBA")
            f = f.crop(f.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
            h = max(10, round(alto(img, x, y) * H)); w = round(f.width * h / f.height)
            bg.alpha_composite(f.resize((w, h)), (round(x * W - w / 2), round(y * H - h)))
            d.ellipse([x * W - 8, y * H - 8, x * W + 8, y * H + 8], outline=(255, 0, 0, 255), width=3)
        bg.convert("RGB").resize((960, 540)).save(out / f"{img}.png")


if __name__ == "__main__":
    simula(sys.argv[1] if len(sys.argv) > 1 else "/tmp/perspectiva", sys.argv[2].split(",") if len(sys.argv) > 2 else None)
