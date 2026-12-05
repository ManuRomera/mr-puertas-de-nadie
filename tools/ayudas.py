#!/usr/bin/env python3
"""Las cinco ayudas, en es y en, sobre los fondos de Codex (assets/ayudas/fondos) -> assets/ayudas/ayuda-N-LANG.webp
Letra: IM Fell English (impreso) y Caveat (a mano), ambas OFL. Uso: python3 tools/ayudas.py"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, "/Volumes/Datos_Dock/FoundryVTT/Trabajo LOGO/marca")
import marca  # noqa: E402
FELL, MANO = str(R / "assets/fonts/IMFellEnglish-Regular.ttf"), str(R / "assets/fonts/Caveat-Regular.ttf")
TINTA = (38, 28, 20)

# (fondo, márgenes x0,y0,x1, [(estilo, texto)])  estilo: t título · p párrafo · f firma a mano · m texto a mano · s sello · l lista · r fila de tabla · e espacio
AYUDAS = {
 1: {"fondo": "orden", "caja": (215, 250, 810), "es": [
   ("t", "CÁRCEL REAL DEL PÓSITO"), ("t2", "Orden de traslado"),
   ("p", "Por mandato del juez de la Lonja, entréguese al portador, para su traslado a la prisión de la Torre del Faro, a la presa"),
   ("m", "Sabina Lauro, de veintiocho años,"), ("p", "por causa de heridas."),
   ("p", "El carro hará parada en el almacén de la sal, donde se dará recibo."), ("e", ""),
   ("p", "Recibido en el almacén de la sal, en la noche de la feria de la sal:"),
   ("fs", "Rui Calvo · Lino Mota · Bento Sá")],
  "en": [
   ("t", "ROYAL GRANARY GAOL"), ("t2", "Transfer order"),
   ("p", "By order of the judge of the Exchange, deliver to the bearer, for transfer to the prison of the Lighthouse Tower, the prisoner"),
   ("m", "Sabina Lauro, aged twenty-eight,"), ("p", "on account of wounding."),
   ("p", "The cart shall stop at the salt warehouse, where a receipt shall be given."), ("e", ""),
   ("p", "Received at the salt warehouse, on the night of the salt fair:"),
   ("fs", "Rui Calvo · Lino Mota · Bento Sá")]},
 2: {"fondo": "nota", "caja": (150, 250, 874), "es": [
   ("m", "Sargento Pires:"), ("e", ""),
   ("m", "Entra por la puerta de la lavandería con dos y el perro. Busca al impresor Nuno Abrantes. Le quiero vivo y para el juez. No toques a nadie más si no te estorba."), ("e", ""),
   ("m", "Cuando le tengas, llévale a la sala redonda. La puerta sin pomo se empuja desde vuestro lado; yo tendré abierta la de roble."), ("e", ""),
   ("f", "— I. Calvo, capitana")],
  "en": [
   ("m", "Sergeant Pires:"), ("e", ""),
   ("m", "Go in through the laundry door with two men and the dog. Find the printer Nuno Abrantes. I want him alive and for the judge. Touch nobody else unless they get in your way."), ("e", ""),
   ("m", "When you have him, take him to the round room. The handleless door is pushed from your side; I'll have the oak one open."), ("e", ""),
   ("f", "— I. Calvo, captain")]},
 3: {"fondo": "nota", "caja": (170, 420, 854), "es": [
   ("m", "La capitana quiere vivo al impresor. Tráelo a la sala redonda. Nadie más tiene que salir mal de esto."), ("e", ""),
   ("f", "— B. P., por orden de la capitana")],
  "en": [
   ("m", "The captain wants the printer alive. Bring him to the round room. Nobody else has to come out of this badly."), ("e", ""),
   ("f", "— B. P., by the captain's order")]},
 4: {"fondo": "tarjeta", "caja": (200, 270, 824), "es": [
   ("t", "Las puertas"), ("e", ""),
   ("l", "Cada sala tiene seis puertas."),
   ("l", "Si se cierran las seis, la sala gira, y lo que había detrás de cada puerta ya no está."),
   ("l", "Una puerta abierta sujeta su sala. Alguien, o algo, tiene que sujetarla: una mano, hierro, una cuerda atada al otro lado."),
   ("l", "Mira antes de cruzar."),
   ("l", "Siempre se baja hacia el centro.")],
  "en": [
   ("t", "The doors"), ("e", ""),
   ("l", "Every room has six doors."),
   ("l", "If all six are shut, the room turns, and what was behind each door is gone."),
   ("l", "An open door holds its room. Someone, or something, has to hold it: a hand, iron, a rope tied on the far side."),
   ("l", "Look before you cross."),
   ("l", "The way to the centre is always down.")]},
 5: {"fondo": "tarjeta", "caja": (200, 260, 824), "es": [
   ("t", "¿Qué puerta abrías?"), ("e", ""),
   ("r", "1 · La de tu casa. Alguien que vive contigo la prestaba."),
   ("r", "2 · Un portal de la calle, junto a la cerería, huyendo de la lluvia."),
   ("r", "3 · El cuerpo de guardia. Sirves en la Guardia, o serviste."),
   ("r", "4 · La escribanía del juzgado. Copias papeles para los jueces."),
   ("r", "5 · El almacén de la sal. Trabajaste allí."),
   ("r", "6 · La sacristía de un templo que esconde gente.")],
  "en": [
   ("t", "Which door were you opening?"), ("e", ""),
   ("r", "1 · Your own front door. Someone who lives with you was lending it."),
   ("r", "2 · A street doorway by the chandlery, out of the rain."),
   ("r", "3 · The guardhouse. You serve in the Watch, or did."),
   ("r", "4 · The court clerks' office. You copy papers for the judges."),
   ("r", "5 · The salt warehouse. You worked there."),
   ("r", "6 · The vestry of a temple that hides people.")]},
}
ESTILO = {"t": (FELL, 50, 1.15, "c"), "t2": (FELL, 40, 1.3, "c"), "p": (FELL, 36, 1.3, "l"), "m": (MANO, 54, 1.1, "l"),
          "f": (MANO, 54, 1.2, "r"), "l": (FELL, 42, 1.3, "l"), "r": (FELL, 40, 1.25, "l"), "e": (FELL, 24, 1, "l"), "fs": (MANO, 44, 1.2, "c")}


def envuelve(d, texto, fuente, ancho):
    lineas, linea = [], ""
    for w in texto.split():
        prueba = (linea + " " + w).strip()
        if d.textlength(prueba, font=fuente) <= ancho: linea = prueba
        else: lineas.append(linea); linea = w
    return lineas + [linea] if linea else lineas


def pinta(n, lang):
    a = AYUDAS[n]; im = Image.open(R / f"assets/ayudas/fondos/{a['fondo']}.webp").convert("RGB"); d = ImageDraw.Draw(im)
    x0, y, x1 = a["caja"]
    for est, texto in a[lang]:
        fam, tam, interl, al = ESTILO[est]; f = ImageFont.truetype(fam, tam)
        if est == "e": y += tam; continue
        sangria = 34 if est == "l" else 0
        for i, ln in enumerate(envuelve(d, texto, f, x1 - x0 - sangria)):
            w = d.textlength(ln, font=f)
            x = {"l": x0 + sangria, "c": (x0 + x1 - w) / 2, "r": x1 - w}[al]
            if est == "l" and i == 0: d.text((x0, y), "•", font=f, fill=TINTA)
            d.text((x, y), ln, font=f, fill=TINTA); y += tam * interl
        y += tam * (0.5 if est in ("l", "r") else 0.35)
    if y > 1500: print(f"AVISO: ayuda {n} {lang} se sale ({y:.0f})")
    im = marca.esquina(im)
    im.save(R / f"assets/ayudas/ayuda-{n}-{lang}.webp", "WEBP", quality=88)


if __name__ == "__main__":
    for n in AYUDAS:
        for lang in ("es", "en"): pinta(n, lang)
    print("ayudas:", sorted(p.name for p in (R / "assets/ayudas").glob("ayuda-*.webp")))
