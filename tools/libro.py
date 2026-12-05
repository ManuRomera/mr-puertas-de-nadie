#!/usr/bin/env python3
"""Maqueta el libro de Las puertas de nadie (HTML → Chrome headless → PDF A4), en español y en inglés, desde la misma fuente
que el módulo: content/diarios-LANG.md, tools/srd.json y el arte de assets/. Portada a sangre, créditos e índice con páginas,
un capítulo por diario (01-12) a dos columnas justificadas con guionado, perfiles del SRD, las cinco ayudas y contraportada.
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
CABECERA = {"antes": "00-portada", "seis": "01-seis-puertas", "hueco": "02-el-hueco", "cocina": "05-cocina", "amaro": "04-cuarto-amaro",
            "polvo": "06-salas-polvo", "cuerdas": "07-sala-cuerdas", "guardias": "03-dormitorio", "imprenta": "08-imprenta",
            "gozne": "09-gozne", "mesa": "11-sala-mesa"}
# figuras dentro del texto: (capítulo, página que abren) -> (escena, pie es, pie en)
LAMINAS = {("gozne", "salidas"): ("10-patio-cereria", "El patio de la cerería", "The chandlery yard")}

TX = {
    "es": dict(sub="¿Quién tiene derecho a saber dónde vives?", pie="Aventura para <b>D&amp;D 5.ª edición</b> · reglas de 2014 y 2024 · 4 personajes de nivel 1–3 · una sesión",
               indice="Índice", cap="Capítulo", perfiles="Apéndice A · Perfiles del SRD", ayudas="Apéndice B · Ayudas para la mesa",
               ayuda="Ayuda", gancho="Cuatro desconocidos abren a la vez cuatro puertas corrientes y caen, cada uno por la suya, en un laberinto de habitaciones escondidas donde vive gente que huyó. Esta noche la Guardia ha forzado la entrada, y cada refugio vuelve a casa de quien más busca a quien vive en él.",
               contra_t="Cada puerta lleva a alguien", contra="Un laberinto de salas escondidas detrás de puertas corrientes. Una cocina que huele a pan, una imprenta con cuarenta hojas cosidas en un abrigo, una sala de cuerdas donde un niño canta bajito. Y una capitana que solo necesita una dirección.",
               contra2="Aventura de una sesión para <b>Dungeons &amp; Dragons 5.ª edición</b>, con reglas de 2014 y de 2024. Tiene módulo para Foundry VTT con escenas, música y fichas.",
               t14="Reglas de 2014 (SRD 5.1)", t24="Reglas de 2024 (SRD 5.2)", quien="Quién", ca="CA", pg="PG", vd="VD",
               nota_perf="Los bloques completos están en el System Reference Document de cada edición (y en el módulo de Foundry, ya montados). Aquí va lo justo para dirigir sin él.",
               cred=lambda: (f"<p><b>Historia, texto, arte, maquetación y módulo de Foundry:</b> Manuel Romera Chinchilla (MR-). Edición {VERSION}. "
                             "Imágenes generadas con IA bajo su dirección y firmadas con la marca MR.</p>"
                             "<p>Esta obra incluye material del <i>System Reference Document 5.1</i> y del <i>System Reference Document 5.2</i> de Wizards of the Coast LLC "
                             "(dnd.wizards.com/resources/systems-reference-document), con licencia Creative Commons Atribución 4.0 Internacional "
                             "(creativecommons.org/licenses/by/4.0/legalcode). Producto independiente, no afiliado a Wizards of the Coast.</p>"
                             "<p>Letras: IM Fell English (Igino Marini), Crimson Text (Sebastian Kosch) y Caveat (Impallari Type), licencia SIL Open Font. "
                             "Se permite imprimir y fotocopiar para uso personal.</p>")),
    "en": dict(sub="Who has the right to know where you live?", pie="An adventure for <b>D&amp;D 5th edition</b> · 2014 and 2024 rules · 4 characters of levels 1–3 · one session",
               indice="Contents", cap="Chapter", perfiles="Appendix A · SRD profiles", ayudas="Appendix B · Handouts for the table",
               ayuda="Handout", gancho="Four strangers open four ordinary doors at the same moment and fall, each through their own, into a maze of hidden rooms where people who ran away now live. Tonight the Watch has forced its way in, and every refuge is returning to the house of whoever most wants to find the person living in it.",
               contra_t="Every door leads to someone", contra="A maze of hidden rooms behind ordinary doors. A kitchen that smells of bread, a print shop with forty sheets sewn into a coat lining, a room of ropes where a child sings softly. And a captain who only needs an address.",
               contra2="A one-session adventure for <b>Dungeons &amp; Dragons 5th edition</b>, with 2014 and 2024 rules. Comes with a Foundry VTT module with scenes, music and stat blocks.",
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
DAN = {"bludgeoning": ("contundente", "bludgeoning")}


def tiradas(s, lang):
    e = lang == "en"
    s = re.sub(r"\[\[/skill (\w+) (\d+)\]\]", lambda m: f"<span class='cd'>{'DC' if e else 'CD'} {m.group(2)} {HAB[m.group(1)][e]}</span>", s)
    s = re.sub(r"\[\[/save (\w+) (\d+)\]\]", lambda m: "<span class='cd'>" + (f"DC {m.group(2)} {SAV[m.group(1)][1]} saving throw" if e
                                                                              else f"salvación de {SAV[m.group(1)][0]} CD {m.group(2)}") + "</span>", s)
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
NOMBRES = {"es": {"Commoner": "Plebeyo", "Guard": "Guardia", "Thug": "Matón", "Tough": "Matón", "Veteran": "Veterano", "Guard Captain": "Capitán de la guardia",
                  "Warrior Veteran": "Guerrero veterano", "Mastiff": "Mastín"}, "en": {}}
CA = {"Commoner": 10, "Guard": 16, "Thug": 11, "Tough": 12, "Veteran": 17, "Mastiff": 12, "Warrior Veteran": 17}  # en 2014 la calcula Foundry por la armadura
PERFIL_24 = {"veterano3": "guerrero"}   # Baltasar a nivel 3 usa el guerrero veterano en 2024
FR = {"0": "0", "0.125": "1/8", "0.25": "1/4", "0.5": "1/2"}
ABR = {"str": "FUE", "dex": "DES", "con": "CON", "int": "INT", "wis": "SAB", "cha": "CAR"}


def bloque(pack, clave, lang):
    a = SRD[pack][clave]; s = a["system"]; t = TX[lang]
    hab = " · ".join(f"{k.upper() if lang == 'en' else ABR[k]} {v['value']}" for k, v in s["abilities"].items())
    cr = FR.get(str(s["details"]["cr"]), str(s["details"]["cr"]))
    ca = s["attributes"]["ac"].get("flat") or CA.get(a["name"], "—")
    n = NOMBRES[lang].get(a["name"], a["name"])
    return f"<b>{esc(n)}</b><br><span class='st'>{t['ca']} {ca} · {t['pg']} {s['attributes']['hp']['max']} · {t['vd']} {cr}</span><br><span class='hab'>{hab}</span>"


def perfiles(lang):
    filas = []
    for slug, base, _, _, n_es, n_en, _ in F.ACTORES:
        k14 = "veterano" if base == "veterano3" else base
        filas.append(f"<tr><td class='quien'>{esc(n_es if lang == 'es' else n_en)}</td><td>{bloque('monsters', k14, lang)}</td>"
                     f"<td>{bloque('actors24', PERFIL_24.get(base, base), lang)}</td></tr>")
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
        img = f'<img class="cabecera" src="{u(f"escenas/{cab}.webp")}" alt="">' if cab else ""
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
<section class="portada"><img src="{u("escenas/00-portada.webp", 2560)}" alt=""><div class="titulo"><h1>{esc(titulo)}</h1><p>{esc(t["sub"])}</p></div>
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
