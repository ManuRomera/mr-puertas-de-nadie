#!/usr/bin/env python3
"""Maqueta el libro de Las puertas de nadie (HTML → Chrome headless → PDF A4), en español y en inglés, desde la misma fuente
que el módulo: content/diarios-LANG.md, tools/srd.json y el arte de assets/. Portada a sangre, créditos e índice con páginas,
un capítulo por diario (01-15) a dos columnas justificadas con guionado, perfiles del SRD, las cinco ayudas y contraportada.
Salida: docs/pdf/Las-puertas-de-nadie.pdf y docs/pdf/Nobodys-Doors.pdf
Uso: python3 tools/libro.py"""
import html, json, re, subprocess, sys
from pathlib import Path
import fitz
import pyphen
from PIL import Image

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
import foundry as F  # noqa: E402  (lee los diarios y los convierte en HTML con el mismo marcado)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SAL = R / "docs" / "pdf"; TMP = Path("/Volumes/Datos_Dock/FoundryVTT/Trabajo PUERTAS/tmp-libro")
A = R / "assets"; FUENTES = R / "tools" / "fonts"
PAPEL = (0.937, 0.906, 0.839)   # --mrp-papel #efe7d6
VERSION = json.loads((R / "module.json").read_text())["version"]
esc = html.escape
NOMBRE = {"es": "Las-puertas-de-nadie", "en": "Nobodys-Doors"}

# capítulo (clave del diario) -> escena de cabecera
CABECERA = {"antes": "15-posada", "seis": "01-seis-puertas", "hueco": "02-el-hueco", "cocina": "05-cocina", "taller": "04-taller",
            "armeria": "12-armeria", "lavanderia": "14-lavanderia", "acertijo": "13-acertijo", "polvo": "06-salas-polvo",
            "imprenta": "08-imprenta", "dormitorio": "03-dormitorio-lia", "gozne": "09-gozne"}
# figuras dentro del texto: (capítulo, página que abren) -> (escena, pie es, pie en)
LAMINAS = {("gozne", "comedor"): ("11-sala-mesa", "El comedor", "The dining room")}

TX = {
    "es": dict(sub="Una mazmorra que gira y una mesa puesta para cuatro", pie="Aventura para <b>D&amp;D 5.ª edición</b> · reglas de 2014 y 2024 · 4 personajes de nivel 3 (con tabla para 1–2) · una sesión de 3–4 horas",
               indice="Índice", cap="Capítulo", perfiles="Apéndice A · Perfiles del SRD", ayudas="Apéndice B · Ayudas para la mesa",
               ayuda="Ayuda", gancho="Cuatro viajeros se duermen en el cuarto grande de una posada y despiertan en una sala de piedra con seis puertas. Una saga colecciona habitaciones con lo que haya dentro, y anoche se llevó la suya. Para salir hay que aprender a girar la mazmorra; por el camino, cuatro pistas dicen para qué los quiere.",
               contra_t="Sentaos. La cena se enfría.", contra="Cubos de piedra con seis puertas que giran al cerrarse. Una cocina que huele a pan, un taller con cuatro respaldos que llevan vuestros nombres, una lavandería donde algo transparente cae siempre hacia el suelo nuevo. Y en el centro, una abuela con delantal que ha puesto la mesa.",
               contra2="Mazmorra de una sesión para <b>Dungeons &amp; Dragons 5.ª edición</b>, con reglas de 2014 y de 2024. Tiene módulo para Foundry VTT con escenas, música, fichas y acciones de guarida.",
               t14="Reglas de 2014 (SRD 5.1)", t24="Reglas de 2024 (SRD 5.2)", quien="Quién", ca="CA", pg="PG", vd="VD",
               nota_perf="Los bloques completos están en el System Reference Document de cada edición (y en el módulo de Foundry, ya montados). Aquí va lo justo para dirigir sin él.",
               cred=lambda: (f"<p><b>Historia, texto, arte, maquetación y módulo de Foundry:</b> Manuel Romera Chinchilla (MR-). Edición {VERSION}. "
                             "Imágenes generadas con IA bajo su dirección y firmadas con la marca MR.</p>"
                             "<p>Esta obra incluye material del <i>System Reference Document 5.1</i> y del <i>System Reference Document 5.2</i> de Wizards of the Coast LLC "
                             "(dnd.wizards.com/resources/systems-reference-document), con licencia Creative Commons Atribución 4.0 Internacional "
                             "(creativecommons.org/licenses/by/4.0/legalcode). Producto independiente, no afiliado a Wizards of the Coast.</p>"
                             "<p>Letras: IM Fell English (Igino Marini), Crimson Text (Sebastian Kosch) y Caveat (Impallari Type), licencia SIL Open Font. "
                             "Se permite imprimir y fotocopiar para uso personal.</p>")),
    "en": dict(sub="A dungeon that turns and a table laid for four", pie="An adventure for <b>D&amp;D 5th edition</b> · 2014 and 2024 rules · 4 characters of 3rd level (with a table for 1st–2nd) · one 3–4 hour session",
               indice="Contents", cap="Chapter", perfiles="Appendix A · SRD profiles", ayudas="Appendix B · Handouts for the table",
               ayuda="Handout", gancho="Four travellers fall asleep in the big room of an inn and wake in a stone room with six doors. A hag collects rooms with whatever is inside, and last night she took theirs. To get out they must learn to turn the dungeon; on the way, four clues tell them what she wants them for.",
               contra_t="Sit down. Supper's getting cold.", contra="Stone cubes with six doors that turn when they are shut. A kitchen that smells of bread, a workshop with four chair backs bearing your names, a laundry where something transparent always falls towards the new floor. And in the centre, a grandmother in an apron who has laid the table.",
               contra2="A one-session dungeon for <b>Dungeons &amp; Dragons 5th edition</b>, with 2014 and 2024 rules. Comes with a Foundry VTT module with scenes, music, stat blocks and lair actions.",
               t14="2014 rules (SRD 5.1)", t24="2024 rules (SRD 5.2)", quien="Who", ca="AC", pg="HP", vd="CR",
               nota_perf="The full stat blocks are in each edition's System Reference Document (and ready-made in the Foundry module). This is just enough to run it without them.",
               cred=lambda: (f"<p><b>Story, text, art, layout and Foundry module:</b> Manuel Romera Chinchilla (MR-). Edition {VERSION}. "
                             "Images generated with AI under his direction and signed with the MR mark.</p>"
                             "<p>This work includes material taken from the <i>System Reference Document 5.1</i> and the <i>System Reference Document 5.2</i> by Wizards of the Coast LLC "
                             "(dnd.wizards.com/resources/systems-reference-document), licensed under the Creative Commons Attribution 4.0 International License "
                             "(creativecommons.org/licenses/by/4.0/legalcode). Independent product, not affiliated with Wizards of the Coast.</p>"
                             "<p>Typefaces: IM Fell English (Igino Marini), Crimson Text (Sebastian Kosch) and Caveat (Impallari Type), SIL Open Font Licence. "
                             "You may print and photocopy it for personal use.</p>")),
}

# tiradas de dnd5e escritas como texto
HAB = {"athletics": ("Fuerza (Atletismo)", "Strength (Athletics)"), "acrobatics": ("Destreza (Acrobacias)", "Dexterity (Acrobatics)"),
       "deception": ("Carisma (Engaño)", "Charisma (Deception)")}
SAV = {"dex": ("Destreza", "Dexterity"), "str": ("Fuerza", "Strength"), "con": ("Constitución", "Constitution"), "wis": ("Sabiduría", "Wisdom")}
DAN = {"bludgeoning": ("contundente", "bludgeoning"), "piercing": ("perforante", "piercing")}


def tiradas(s, lang):
    e = lang == "en"
    s = re.sub(r"\[\[/skill (\w+) (\d+)\]\]", lambda m: f"<span class='cd'>{'DC' if e else 'CD'} {m.group(2)} {HAB[m.group(1)][e]}</span>", s)
    s = re.sub(r"\[\[/save (\w+) (\d+)\]\]", lambda m: "<span class='cd'>" + (f"DC {m.group(2)} {SAV[m.group(1)][1]} saving throw" if e
                                                                              else f"salvación de {SAV[m.group(1)][0]} CD {m.group(2)}") + "</span>", s)
    s = re.sub(r"\[\[/check (\w+) (\d+)\]\]", lambda m: "<span class='cd'>" + (f"DC {m.group(2)} {SAV[m.group(1)][1]} check" if e
                                                                             else f"prueba de {SAV[m.group(1)][0]} CD {m.group(2)}") + "</span>", s)
    return re.sub(r"\[\[/damage (\S+) (\w+)\]\]", lambda m: "<span class='cd'>" + (f"{m.group(1)} {DAN[m.group(2)][1]} damage" if e
                                                                                  else f"{m.group(1)} de daño {DAN[m.group(2)][0]}") + "</span>", s)


def enlaces(s, lang):
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"@(?:Actor|Pag)\[[\w-]+\]\{(.+?)\}", r"\1", s)
    s = re.sub(r"@Ayuda\[(\d)\]\{(.+?)\}", r"\2", s)
    s = re.sub(r"\b(diario|journal)s? (\d\d)\b", lambda m: ("capítulo " if m.group(1) == "diario" else "chapter ") + str(int(m.group(2))), s)
    s = {"Diarios": "Capítulos", "Journals": "Chapters"}.get(s, s)
    return tiradas(s, lang)


F.enlaces = enlaces   # bloques() usa la del módulo: en el libro, los enlaces de Foundry pasan a texto


def u(p, ancho=2000):
    """Chrome incrusta los WebP descomprimidos: se pasan a JPEG (o PNG si tienen transparencia) a un tamaño de imprenta."""
    src = p if isinstance(p, Path) else A / p
    out = TMP / "img" / str(src.relative_to(R)).replace("/", "_")
    im = Image.open(src)
    alfa = im.mode in ("RGBA", "LA") and im.getchannel("A").getextrema()[0] < 250
    out = out.with_suffix(".png" if alfa else ".jpg")
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        out.parent.mkdir(parents=True, exist_ok=True)
        im.thumbnail((ancho, ancho), Image.LANCZOS)
        im.save(out, optimize=True) if alfa else im.convert("RGB").save(out, quality=86, optimize=True)
    return out.as_uri()


def guiona(h, lang):
    g = pyphen.Pyphen(lang="es" if lang == "es" else "en_GB", left=3, right=3)
    def palabra(m):
        w = m.group(0)
        return g.inserted(w, hyphen="­") if len(w) >= 7 and w.islower() else w
    return re.sub(r">([^<]+)<", lambda m: ">" + re.sub(r"[a-záéíóúñüç]+", palabra, m.group(1)) + "<", h)


# ------------------------------------------------------------------ perfiles del SRD
SRD = json.load(open(R / "tools" / "srd.json"))
NOMBRES = {"es": {"Commoner": "Plebeyo", "Green Hag": "Saga verde", "Flying Sword": "Espada voladora", "Animated Flying Sword": "Espada voladora",
                  "Animated Armor": "Armadura animada", "Darkmantle": "Capa oscura", "Gray Ooze": "Cieno gris", "Ochre Jelly": "Jalea ocre",
                  "Gelatinous Cube": "Cubo gelatinoso"}, "en": {}}
FR = {"0": "0", "0.125": "1/8", "0.25": "1/4", "0.5": "1/2"}
ABR = {"str": "FUE", "dex": "DES", "con": "CON", "int": "INT", "wis": "SAB", "cha": "CAR"}


def bloque(pack, clave, lang):
    a = SRD[pack][clave]; s = a["system"]; t = TX[lang]
    hab = " · ".join(f"{k.upper() if lang == 'en' else ABR[k]} {v['value']}" for k, v in s["abilities"].items())
    cr = FR.get(str(s["details"]["cr"]), str(s["details"]["cr"]))
    ca = s["attributes"]["ac"].get("flat") or 10 + (s["abilities"]["dex"]["value"] - 10) // 2  # «default»: 10 + Destreza
    n = NOMBRES[lang].get(a["name"], a["name"])
    return f"<b>{esc(n)}</b><br><span class='st'>{t['ca']} {ca} · {t['pg']} {s['attributes']['hp']['max']} · {t['vd']} {cr}</span><br><span class='hab'>{hab}</span>"


def perfiles(lang):
    filas = []
    for slug, base, _, _, n_es, n_en, _ in F.ACTORES:
        filas.append(f"<tr><td class='quien'>{esc(n_es if lang == 'es' else n_en)}</td><td>{bloque('monsters', base, lang)}</td>"
                     f"<td>{bloque('actors24', base, lang)}</td></tr>")
    t = TX[lang]; k, tit = t["perfiles"].split(" · ")
    return (f'<section class="cap nueva apendice"><header><p class="kick">{esc(k)}</p><h1>{esc(tit)}</h1></header>'
            f'<p class="nota">{t["nota_perf"]}</p><table class="perfiles"><thead><tr><th>{t["quien"]}</th><th>{t["t14"]}</th><th>{t["t24"]}</th></tr></thead>'
            f'<tbody>{"".join(filas)}</tbody></table></section>')


# ------------------------------------------------------------------ capítulos
def quien_es_quien(ps, lang):
    out = []
    for pc, pn, lineas in ps:
        lineas = [l for l in lineas if not l.startswith("@Actor")]
        retrato = A / "actores" / "retratos" / f"{pc}.webp"
        img = f'<img class="retrato" src="{u(retrato, 700)}" alt="">' if retrato.exists() else ""
        out.append(f'<div class="persona">{img}<h2>{esc(pn)}</h2>{guiona(F.bloques(lineas, lang), lang)}</div>')
    return '<div class="cols">' + "".join(out) + "</div>"


def capitulos(lang):
    caps = []
    for jc, nombre, ps in F.lee(lang):
        if jc in ("guia", "ayudas"):
            continue
        num, titulo = nombre.split(" · ", 1)
        if jc == "personas":
            cuerpo = quien_es_quien(ps, lang)
        else:
            partes = []
            for pc, pn, lineas in ps:
                h = F.bloques(lineas, lang)
                if pn != titulo:
                    h = f"<h2>{esc(pn)}</h2>" + h
                if (jc, pc) in LAMINAS:   # la lámina abre la página que describe
                    e_, c_es, c_en = LAMINAS[(jc, pc)]
                    partes.append(f'<figure class="ancha"><img src="{u(f"escenas/{e_}.webp")}" alt=""><figcaption>{esc(c_es if lang == "es" else c_en)}</figcaption></figure>')
                partes.append(f'<div class="cols">{guiona(h, lang)}</div>')
            cuerpo = "".join(partes)
        cab = CABECERA.get(jc)
        img = f'<img class="cabecera" src="{u(f"escenas/{cab}.webp")}" alt="">' if cab and (A / "escenas" / f"{cab}.webp").exists() else ""
        caps.append({"id": jc, "titulo": titulo, "html": f'<section class="cap nueva" id="{jc}">{img}<header><p class="kick">{TX[lang]["cap"]} {int(num)}</p>'
                     f'<h1>{esc(titulo)}</h1></header>{cuerpo}</section>'})
    return caps


def ayudas(lang):
    t = TX[lang]
    return "".join(f'<section class="pag ayuda"><p class="kick">{esc(t["ayudas"])}</p><h1>{t["ayuda"]} {n} · {esc(F.AYUDAS[n][lang])}</h1>'
                   f'<img src="{u(f"ayudas/ayuda-{n}-{lang}.webp", 1536)}" alt=""></section>' for n in F.AYUDAS)


def ancla(lang, clave):
    """Título grande por el que se busca la página del apéndice en el PDF."""
    return TX[lang][clave].split(" · ")[1] if clave == "perfiles" else f'{TX[lang]["ayuda"]} 1 · {F.AYUDAS[1][lang]}'


def documento(lang, pags=None):
    pags = pags or {}; t = TX[lang]
    css = (R / "tools" / "libro.css").read_text().replace("FUENTES/", FUENTES.as_uri() + "/").replace("ASSETS/", A.as_uri() + "/")
    caps = capitulos(lang)
    indice = "".join(f'<li><span>{i + 1}</span><b>{esc(c["titulo"])}</b><i>{pags.get(c["titulo"], "")}</i></li>' for i, c in enumerate(caps))
    for clave in ("perfiles", "ayudas"):
        k, tit = t[clave].split(" · ")
        indice += f'<li><span>{k.split()[-1]}</span><b>{esc(tit)}</b><i>{pags.get(ancla(lang, clave), "")}</i></li>'
    logo = u(FUENTES / "mr-logo-marfil.png", 600)
    titulo = F.TITULO[lang].replace("MR- ", "")
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{esc(titulo)}</title><style>{css}</style></head><body>
<section class="portada"><img src="{u("escenas/00-portada-coleccionista.webp", 2560)}" alt=""><div class="titulo"><h1>{esc(titulo)}</h1><p>{esc(t["sub"])}</p></div>
<div class="pie"><span>{t["pie"]}</span><img src="{logo}" alt="MR"></div></section>
<section class="pag creditos"><p class="gancho">{esc(t["gancho"])}</p><h2>{t["indice"]}</h2><ol class="indice">{indice}</ol><div class="cred">{t["cred"]()}</div></section>
{"".join(c["html"] for c in caps)}
{perfiles(lang)}
{ayudas(lang)}
<section class="contra"><img src="{u("escenas/11-sala-mesa.webp", 2560)}" alt=""><div><h2>{esc(t["contra_t"])}</h2><p>{esc(t["contra"])}</p><p>{t["contra2"]}</p>
<img class="logo" src="{logo}" alt="MR"></div></section>
</body></html>"""


def imprime(h, nombre):
    TMP.mkdir(parents=True, exist_ok=True); SAL.mkdir(parents=True, exist_ok=True)
    f = TMP / f"{nombre}.html"; f.write_text(h, encoding="utf-8")
    pdf = SAL / f"{nombre}.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", "--virtual-time-budget=30000",
                    f"--print-to-pdf={pdf}", f.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = fitz.open(pdf)
    for p in d:   # papel a sangre por debajo: Chrome deja los márgenes en blanco
        p.draw_rect(p.rect, color=None, fill=PAPEL, overlay=False)
    tmp = pdf.with_suffix(".tmp.pdf"); d.save(tmp, garbage=3, deflate=True); d.close(); tmp.replace(pdf)
    return pdf


def paginas(pdf, titulos):
    d = fitz.open(pdf); res = {}
    for i, p in enumerate(d):
        for b in p.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                if not ln["spans"] or max(sp["size"] for sp in ln["spans"]) < 20:
                    continue
                txt = " ".join("".join(sp["text"] for sp in ln["spans"]).replace("­", "").split()).lower()
                for t in titulos:
                    if len(txt) > 3 and t.lower().startswith(txt) and t not in res:
                        res[t] = i + 1
    return res


if __name__ == "__main__":
    F.ids_paginas()
    for lang in ("es", "en"):
        titulos = [c["titulo"] for c in capitulos(lang)] + [ancla(lang, k) for k in ("perfiles", "ayudas")]
        pdf = imprime(documento(lang), NOMBRE[lang])
        pdf = imprime(documento(lang, paginas(pdf, titulos)), NOMBRE[lang])
        print(pdf.name, fitz.open(pdf).page_count, "páginas", f"{pdf.stat().st_size / 1e6:.1f} MB")
