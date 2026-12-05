#!/usr/bin/env python3
"""Primeros planos de las escenas: recorta los objetos que quedan delante de los personajes (mesas, barras, sofás, coches…)
para ponerlos como baldosa por encima de las fichas, de modo que las figuras queden «al otro lado» y tapadas en parte.
1) profundidad: mapa de profundidad de cada fondo con Depth Anything V2 (Hugging Face), en art_src/profundidad/<escena>.png
2) recorte: dentro de la zona marcada a mano para cada objeto se queda solo lo que está MÁS CERCA de la cámara que el suelo donde
   se pone a los personajes (punto de referencia), así el borde sigue la silueta real del objeto. Un webp por objeto, recortado a su
   silueta (assets/primer-plano/<escena>-<n>.webp), y content/primer-plano.json: escena → [{src, x, y, w, h, base}] en fracciones.
   foundry.py hace una baldosa por objeto a elevación base×100 y scripts/primer-plano.mjs da a cada ficha la altura de sus pies ×100:
   quien tiene los pies por encima de la base queda detrás (tapado) y quien los tiene por debajo, delante (encima).
3) prueba <carpeta>: montaje de control con figuras en las anclas y detrás de cada objeto, ordenadas como en Foundry.
Necesita el entorno «Trabajo CASTINEIRA/venv-profundidad» (torch, transformers, opencv, scipy).
Uso: venv/bin/python tools/profundidad.py profundidad|recorte|prueba [escena,…]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

R = Path(__file__).resolve().parent.parent
ESC = R / "assets" / "escenas"
DEP = R / "art_src" / "profundidad"
OUT = R / "assets" / "primer-plano"
MOD = "mr-puertas-de-nadie"

# escena -> lista de (zona [(x,y)…] en fracciones de la imagen, punto de suelo detrás del objeto (x,y), margen relativo,
#   margen negativo = umbral fijo, sin la recta del suelo (zonas sin suelo libre: sillas tras una mesa, la camilla, las estatuas…);
#   un objeto por mueble: si dos comparten zona, el de atrás tapa a quien está entre los dos.
#   base = altura (fracción) del borde delantero del objeto sobre el suelo; 1.0 si llega al borde inferior de la imagen.
#   Lo que queda bajo la base no se recorta (es suelo de delante) y es la línea que ordena las fichas: pies por encima = detrás)
PRIMER_PLANO = {
    "03-dormitorio-lia": [([(0, 0.55), (0.38, 0.55), (0.38, 1), (0, 1)], (0.55, 0.85), 0.05, 1.0)],
    "15-posada": [([(0, 0.6), (0.36, 0.6), (0.36, 1), (0, 1)], (0.5, 0.85), 0.05, 1.0),
                  ([(0.78, 0.66), (1, 0.66), (1, 1), (0.78, 1)], (0.6, 0.85), 0.05, 1.0)],
    "04-taller": [([(0.28, 0.5), (0.78, 0.5), (0.78, 0.88), (0.28, 0.88)], (0.5, 0.55), -0.05, 0.88)],
    "12-armeria": [([(0, 0.3), (0.14, 0.3), (0.14, 1), (0, 1)], (0.4, 0.85), 0.05, 1.0),
                   ([(0.82, 0.3), (1, 0.3), (1, 1), (0.82, 1)], (0.6, 0.85), 0.05, 1.0)],
    "14-lavanderia": [([(0, 0.66), (0.22, 0.66), (0.22, 1), (0, 1)], (0.35, 0.85), 0.05, 1.0),
                      ([(0.82, 0.6), (1, 0.6), (1, 1), (0.82, 1)], (0.65, 0.85), 0.05, 1.0)],
    "08-imprenta": [([(0, 0.72), (0.3, 0.72), (0.3, 1), (0, 1)], (0.45, 0.85), 0.05, 1.0),
                    ([(0.78, 0.75), (1, 0.75), (1, 1), (0.78, 1)], (0.7, 0.85), 0.05, 1.0)],
    "11-sala-mesa": [([(0.2, 0.45), (0.65, 0.45), (0.65, 0.98), (0.2, 0.98)], (0.45, 0.6), -0.05, 0.98)],
}


def profundidad(solo=None):
    import torch
    from transformers import pipeline
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Base-hf", device=dev)
    DEP.mkdir(parents=True, exist_ok=True)
    for f in sorted(ESC.glob("*.webp")):
        if solo and f.stem not in solo: continue
        im = Image.open(f).convert("RGB")
        d = pipe(im)["predicted_depth"]
        d = torch.nn.functional.interpolate(d[None] if d.dim() == 3 else d[None, None], size=im.size[::-1], mode="bicubic")[0, 0].cpu().numpy()
        d = (d - d.min()) / (d.max() - d.min() + 1e-9)
        Image.fromarray((d * 65535).astype(np.uint16)).save(DEP / f"{f.stem}.png")
        print("profundidad", f.stem, flush=True)


def pendiente_suelo(d, img):
    """Pendiente (profundidad por fila) del suelo: en el suelo la profundidad crece hacia abajo de forma regular y en las caras
    verticales casi no cambia. Mediana del gradiente vertical en la mitad baja donde crece (igual que en mr-eidolon)."""
    sys.path.insert(0, str(R / "tools")); import perspectiva as P
    H = d.shape[0]
    gy = np.gradient(d, axis=0)[int(max(P.PERSPECTIVA[img][0], 0.5) * H):]
    g = gy[gy > 1e-5]
    return float(np.median(g)) if g.size else 0.0


def mascara(img, zona, ref, margen, base):
    import cv2
    from scipy import ndimage
    d = np.asarray(Image.open(DEP / f"{img}.png")).astype(np.float32) / 65535.0
    H, W = d.shape
    poly = np.zeros((H, W), np.uint8)
    cv2.fillPoly(poly, [np.array([[x * W, y * H] for x, y in zona], np.int32)], 1)
    poly[int(base * H) + 1:] = 0                      # bajo la base solo hay suelo de delante: no tapa a nadie
    # ref: los pies del personaje que queda detrás. Se mide el suelo justo ahí: todo lo que esté más cerca le tapa.
    rx, ry = int(ref[0] * W), int(ref[1] * H)
    suelo = float(np.median(d[max(0, ry - 6):ry + 2, max(0, rx - 10):rx + 10]))
    # El suelo se acerca a la cámara fila a fila: con un umbral fijo el suelo de delante entraba en la pieza y tapaba los pies de las
    # fichas. Recta del suelo d = suelo + pendiente·(y − ry); por encima de ry, el umbral de siempre. Margen negativo = sin recta
    # (objetos bajos que la recta se come; vale si no hay suelo libre en la zona).
    filas = np.arange(H, dtype=np.float32)[:, None]
    plano = suelo if margen < 0 else np.maximum(suelo, suelo + pendiente_suelo(d, img) * (filas - ry))
    margen = abs(margen)
    m = (poly > 0) & (d > plano + margen)             # Depth Anything: valor alto = cerca
    m = ndimage.binary_opening(m, iterations=2)
    m = ndimage.binary_closing(m, iterations=4)
    m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m)                         # fuera las islas pequeñas
    if n:
        tam = ndimage.sum(m, lab, range(1, n + 1))
        m = np.isin(lab, 1 + np.where(tam > 0.004 * H * W)[0])
    return m


def recorte(solo=None):
    OUT.mkdir(parents=True, exist_ok=True)
    js = R / "content" / "primer-plano.json"
    datos = json.loads(js.read_text()) if js.exists() else {}
    datos = {k: v for k, v in datos.items() if isinstance(v, list)}   # fuera el formato de la 1.2.0 (una ruta por escena)
    for img, objetos in PRIMER_PLANO.items():
        if solo and img not in solo: continue
        for viejo in list(OUT.glob(f"{img}-*.webp")) + [OUT / f"{img}.webp"]:
            if viejo.exists(): viejo.unlink()
        im = Image.open(ESC / f"{img}.webp").convert("RGBA"); W, H = im.size
        datos[img] = []
        for n, (zona, ref, margen, base) in enumerate(objetos):
            m = mascara(img, zona, ref, margen, base)
            if not m.any(): print("VACÍO", img, n); continue
            a = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
            pieza = im.copy(); pieza.putalpha(a)
            x0, y0, x1, y1 = a.getbbox()
            pieza.crop((x0, y0, x1, y1)).save(OUT / f"{img}-{n + 1}.webp", "WEBP", quality=88, method=6)
            datos[img].append({"src": f"modules/{MOD}/assets/primer-plano/{img}-{n + 1}.webp", "x": x0 / W, "y": y0 / H, "w": (x1 - x0) / W,
                               "h": (y1 - y0) / H, "base": base})
            print("recorte", f"{img}-{n + 1}", f"{m.mean() * 100:.1f} %", flush=True)
    json.dump(datos, open(js, "w"), ensure_ascii=False, indent=1)


def prueba(carpeta, solo=None):
    """Fondo + figuras (perspectiva de Dirección) en las anclas y en el punto de detrás de cada objeto, ordenadas con los objetos por
    altura de pies / base, como hace el módulo en Foundry. A la derecha, los recortes sobre verde."""
    sys.path.insert(0, str(R / "tools")); import perspectiva as P
    out = Path(carpeta); out.mkdir(parents=True, exist_ok=True)
    figs = []
    for n in ("sabina", "damian", "nuno", "guardia", "teo"):
        f = Image.open(R / "assets" / "actores" / "figuras" / f"{n}.webp").convert("RGBA")
        figs.append(f.crop(f.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()))
    todos = json.loads((R / "content" / "primer-plano.json").read_text())
    for img in PRIMER_PLANO:
        if solo and img not in solo: continue
        bg = Image.open(ESC / f"{img}.webp").convert("RGBA"); W, H = bg.size
        pieza = lambda p: Image.open(R / p["src"].removeprefix(f"modules/{MOD}/")).convert("RGBA")
        puntos = [tuple(r) for _z, r, _m, _b in PRIMER_PLANO[img]] + [tuple(a) for a in P.PERSPECTIVA[img][2]]
        capas = [(p["base"], 0, p) for p in todos[img]] + [(y, 1, (x, y, k)) for k, (x, y) in enumerate(sorted(puntos, key=lambda a: a[1]))]
        verde = Image.new("RGBA", (W, H), (90, 140, 90, 255))
        for _e, tipo, v in sorted(capas, key=lambda c: (c[0], c[1])):   # empate: la ficha encima, como en Foundry
            if tipo == 0:
                pos = (round(v["x"] * W), round(v["y"] * H)); bg.alpha_composite(pieza(v), pos); verde.alpha_composite(pieza(v), pos)
            else:
                x, y, k = v; f = figs[k % len(figs)]; h = max(10, round(P.alto(img, x, y) * H)); w = round(f.width * h / f.height)
                bg.alpha_composite(f.resize((w, h)), (round(x * W - w / 2), round(y * H - h)))
        hoja = Image.new("RGB", (1920, 540)); hoja.paste(bg.convert("RGB").resize((960, 540)), (0, 0)); hoja.paste(verde.convert("RGB").resize((960, 540)), (960, 0))
        hoja.save(out / f"{img}.jpg", quality=82)


if __name__ == "__main__":
    accion = sys.argv[1]; solo = sys.argv[2].split(",") if len(sys.argv) > 2 and accion != "prueba" else None
    if accion == "profundidad": profundidad(solo)
    elif accion == "recorte": recorte(solo)
    else: prueba(sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
