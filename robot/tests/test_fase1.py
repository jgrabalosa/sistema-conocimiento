"""Fase 1: capítulos (PDF y papel), fichas, ampliaciones, cierre por inactividad, mapa,
barreras, estudio, repaso y bot. Con una bóveda, un Zotero y un PDF falsos, y una API falsa."""

import json
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from robot_conocimiento import (avance, bot, escribir, estado, examen, libros, material, noche, notas, pdf,
                                repaso, zotero)

AHORA = datetime.now(timezone.utc)


# ---------- piezas falsas ----------

def hace(**kw) -> str:
    return (AHORA - timedelta(**kw)).strftime("%Y-%m-%d %H:%M:%S")


def envejecer(ruta: Path, minutos: int = 60):
    t = time.time() - minutos * 60
    for p in ([ruta] if ruta.is_file() else ruta.rglob("*")):
        os.utime(p, (t, t))


def crear_pdf(ruta: Path, paginas: int = 30):
    import pymupdf

    doc = pymupdf.open()
    for i in range(paginas):
        p = doc.new_page()
        p.insert_text((72, 72), f"Texto de la pagina {i + 1}. La virtud esta en el termino medio.")
    doc.set_toc([[1, "Introducción", 1], [1, "1. Primero", 5], [1, "2. Segundo", 15], [1, "3. Tercero", 25]])
    ruta.parent.mkdir(parents=True, exist_ok=True)
    doc.save(ruta)


class ZoteroFalso:
    """Una base de datos con el esquema mínimo que usa el robot."""

    def __init__(self, carpeta: Path):
        self.carpeta = carpeta
        carpeta.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(carpeta / "zotero.sqlite")
        self.con.executescript("""
        create table collections (collectionID integer primary key, collectionName text, parentCollectionID int);
        create table collectionItems (collectionID int, itemID int);
        create table items (itemID integer primary key, key text, dateAdded text);
        create table itemAttachments (itemID integer primary key, parentItemID int, path text, contentType text);
        create table fields (fieldID integer primary key, fieldName text);
        create table itemDataValues (valueID integer primary key, value text);
        create table itemData (itemID int, fieldID int, valueID int);
        create table itemAnnotations (itemID integer primary key, parentItemID int, type int, text text,
            comment text, color text, pageLabel text, sortIndex text);
        create table syncedSettings (setting text, libraryID int, value text);
        insert into fields values (1, 'title');
        insert into collections values (12, 'Libros', null), (13, 'Técnicos', 12), (14, 'Divulgación', 12),
            (2, 'Estudio', null), (10, 'Python', 2);
        """)
        self.n = 1000

    def pdf(self, clave, titulo, coleccion, paginas=30, ultima=None):
        self.n += 1
        iid = self.n
        nombre = f"{titulo}.pdf"
        crear_pdf(self.carpeta / "storage" / clave / nombre, paginas)
        self.con.execute("insert into items values (?,?,?)", (iid, clave, hace(days=30)))
        self.con.execute("insert into itemAttachments values (?,?,?,?)", (iid, None, f"storage:{nombre}", "application/pdf"))
        self.con.execute("insert into itemDataValues values (?,?)", (iid, titulo))
        self.con.execute("insert into itemData values (?,?,?)", (iid, 1, iid))
        self.con.execute("insert into collectionItems values (?,?)", (coleccion, iid))
        if ultima is not None:
            self.posicion(clave, ultima)
        self.con.commit()
        return iid

    def posicion(self, clave, pagina):
        self.con.execute("delete from syncedSettings where setting = ?", (f"lastPageIndex_u_{clave}",))
        self.con.execute("insert into syncedSettings values (?,?,?)", (f"lastPageIndex_u_{clave}", 1, str(pagina)))
        self.con.commit()

    def subrayado(self, padre, clave, texto, indice, color="#ffd400", comentario="", tipo=1, fecha=None):
        self.n += 1
        self.con.execute("insert into items values (?,?,?)", (self.n, clave, fecha or hace(days=1)))
        self.con.execute("insert into itemAnnotations values (?,?,?,?,?,?,?,?)",
                         (self.n, padre, tipo, texto, comentario, color, str(indice + 1), f"{indice:05d}|000001|00100"))
        self.con.commit()


def respuesta_capitulo(n_subs: int, ideas: int = 2, **extra):
    r = {
        "titulo_capitulo": "", "rama_libro": "filosofia",
        "subrayados": [{"origen": [i], "texto": f"Subrayado limpio {i}.", "pagina": str(i + 5), "marca": "",
                        "duda_dictado": ""} for i in range(n_subs)],
        "idea_capitulo": "La idea del capítulo.",
        "ideas": [{"accion": "nueva", "ampliar_idea": "", "titulo": f"La idea número {k} afirma algo",
                   "texto": f"Texto de la idea {k} con [[Aristóteles]].", "pregunta": "¿Por qué?",
                   "respuesta": "Porque sí.", "conceptos": ["Virtud"], "autores": ["Aristóteles"],
                   "relacionadas": [], "subrayados": [0], "rama": ""} for k in range(ideas)],
        "justificacion_ideas_introduccion": "",
        "ideas_investigacion": [],
        "feedback": {"valoracion": "Bien.", "cubre": "Lo esencial.",
                     "falta": [{"que": "El ejemplo del arquero", "pagina": "12"}], "consejo": "Numera los pasos."},
        "apuntes": [], "fuentes": [],
    }
    r.update(extra)
    return r


class APIFalsa:
    """Cliente de Anthropic falso: lotes, conteo y mensajes. `respuestas[trabajo]` = función(params) → dict."""

    def __init__(self, respuestas=None):
        self.respuestas = respuestas or {}
        self.lotes = {}
        self.creados = []
        self.directas = []
        cli = self

        class Lotes:
            def create(self, requests):
                lid = f"lote{len(cli.lotes) + 1}"
                cli.lotes[lid] = requests
                cli.creados.append(requests)
                return SimpleNamespace(id=lid)

            def retrieve(self, lid):
                return SimpleNamespace(processing_status="ended")

            def results(self, lid):
                for r in cli.lotes[lid]:
                    trabajo = r["custom_id"].split("-")[0]
                    f = cli.respuestas.get(trabajo)
                    if f is None:
                        yield SimpleNamespace(custom_id=r["custom_id"], result=SimpleNamespace(
                            type="errored", error={"error": {"type": "api_error", "message": "x"}}))
                        continue
                    yield SimpleNamespace(custom_id=r["custom_id"], result=SimpleNamespace(
                        type="succeeded", message=cli._mensaje(json.dumps(f(r["params"]), ensure_ascii=False))))

        class Mensajes:
            batches = Lotes()

            def count_tokens(self, **kw):
                return SimpleNamespace(input_tokens=len(json.dumps(kw, ensure_ascii=False)) // 4)

            def create(self, **kw):
                cli.directas.append(kw)
                f = cli.respuestas["directa"]
                return cli._mensaje(json.dumps(f(kw), ensure_ascii=False))

        self.messages = Mensajes()

    def _mensaje(self, texto):
        return SimpleNamespace(id="msg", content=[SimpleNamespace(type="text", text=texto)],
                               usage=SimpleNamespace(input_tokens=1000, output_tokens=500,
                                                     cache_creation_input_tokens=0, cache_read_input_tokens=0,
                                                     server_tool_use=SimpleNamespace(web_search_requests=1)))


def encender(cfg, **trabajos):
    object.__setattr__(cfg, "trabajos", dict(cfg.trabajos, **trabajos))


@pytest.fixture
def boveda(cfg):
    guia = cfg.boveda / "99 Sistema" / "Guía del sistema de conocimiento.md"
    guia.parent.mkdir(parents=True)
    guia.write_text("# Guía\n\n### Cómo subrayar (según el libro)\nRegla común.\n\n"
                    "### Al terminar cada capítulo\n1. El lector dicta.\n\n## 5. Repaso\nNada.\n\n"
                    "## 10. Guía de estilo\nSin H1.\n", encoding="utf-8")
    for d in (cfg.dir_libros, cfg.dir_tecnicos, cfg.dir_ideas, cfg.dir_conceptos, cfg.dir_autores):
        d.mkdir(parents=True, exist_ok=True)
    (cfg.dir_autores / "Aristóteles.md").write_text("---\ntags: [personaje-historico]\n---\n", encoding="utf-8")
    (cfg.dir_conceptos / "Virtud.md").write_text("---\naliases: [Areté]\n---\n", encoding="utf-8")
    return cfg


@pytest.fixture
def zot(cfg):
    return ZoteroFalso(cfg.zotero)


# ---------- piezas sueltas ----------

def test_capitulos_de_indices_reales():
    # Ensayo: nivel 1 sin numerar
    caps = pdf.capitulos_de_indice([[1, "Título", 3], [1, "Prólogo", 14], [1, "El método", 21],
                                    [1, "La caja de herramientas", 120], [1, "Notas", 251]], 270)
    assert [c.titulo for c in caps] == ["Título", "Prólogo", "El método", "La caja de herramientas", "Notas"]
    assert caps[2].inicio == 20 and caps[2].fin == 118 and caps[-1].fin == 269
    # Libro técnico con partes en el nivel 2, capítulos numerados en el 3
    toc = [[1, "LIBRO", 1], [2, "PREÁMBULO", 18], [2, "INTRODUCCIÓN", 21], [3, "¿PARA QUIÉN?", 22],
           [2, "PARTE I: REDES", 31], [3, "1. INCRUSTACIONES", 32], [4, "EJERCICIOS", 37],
           [3, "2. AUTOSUPERVISADO", 39], [2, "PARTE II: VISIÓN", 60], [3, "3. POCOS GOLPES", 61]]
    caps = pdf.capitulos_de_indice(toc, 342)
    nombres = {c.id: (c.titulo, c.parte) for c in caps}
    assert nombres["p1-c01"] == ("1. INCRUSTACIONES", "PARTE I: REDES")
    assert nombres["p2-c03"][1] == "PARTE II: VISIÓN"
    assert any(c.titulo == "INTRODUCCIÓN" for c in caps) and not any(c.titulo == "¿PARA QUIÉN?" for c in caps)
    inc = next(c for c in caps if c.id == "p1-c01")
    assert inc.inicio == 31 and inc.fin == 37  # hasta la página antes del capítulo 2 (39)
    # Libro técnico: numerados en el nivel 1
    caps = pdf.capitulos_de_indice([[1, "Prefacio", 10], [2, "¿Quién?", 11], [1, "1. Ventajas", 20],
                                    [2, "Sistemas", 25], [1, "2. Requisitos", 71]], 1206)
    assert [c.id for c in caps] == ["e01", "c01", "c02"]


def test_dictado_de_papel(tmp_path):
    ruta = tmp_path / "d.md"
    ruta.write_text("""---
tipo: dictado
libro: "Cartas a Lucilio - Séneca"
capitulo: 2
titulo_capitulo: "El control"
fin_libro: false
---
> [estrella] Lo que depende de ti. (p. 34)
> [entero] Un pasaje entero que gusta. (p. 35)
> Sin marca ni página.
*Tu apunte:* esto me recuerda a Epicteto.

**Dudas del dictado:**
- «simétrico» → «asimétrico» (confirmado)
""", encoding="utf-8")
    e = material.leer_dictado(ruta)
    assert e.cap_id == "c02" and e.libro.startswith("Cartas a Lucilio")
    assert [(s.marca, s.pagina) for s in e.subrayados] == [("estrella", "34"), ("entero", "35"), ("", "")]
    assert e.apuntes == ["esto me recuerda a Epicteto."] and e.dudas[0].endswith("(confirmado)")
    assert material.cap_id_normalizado("P1 C2") == "p1-c02" and material.cap_id_normalizado("intro") == "intro"


def test_poner_props_no_toca_lo_demas():
    texto = "---\ncategories:\n  - \"[[Libros]]\"\nrama: filosofia\nautor:\n  - \"[[X]]\"\n---\ncuerpo\n"
    nuevo = notas.poner_props(texto, {"rama": "ciencia", "avance": "30"})
    assert nuevo.startswith("---\ncategories:\n  - \"[[Libros]]\"\nrama: ciencia\nautor:\n  - \"[[X]]\"\navance: \"30\"\n---\ncuerpo")
    assert notas.separar(nuevo)[0]["avance"] == "30"


def test_marcas_de_zotero():
    A = zotero.Anotacion
    assert A("k", 1, "t", "", "#ff6666", "1", 0, "", "").marca == "estrella"
    assert A("k", 1, "t", "entero", "#ffd400", "1", 0, "", "").marca == "entero"
    assert A("k", 1, "t", "2", "#ffd400", "1", 0, "", "").marca == "paso 2"
    a = A("k", 1, "t", "esto lo dijo Séneca", "#ffd400", "1", 0, "", "")
    assert a.marca == "" and a.apunte == "esto lo dijo Séneca"
    assert A("k", 2, "", "nota", "", "1", 0, "", "").marca == "apunte"


def test_donde_del_hueco():
    assert escribir._donde("45") == " (p. 45)" and escribir._donde("p. 10-11") == " (p. 10-11)"
    assert escribir._donde("principio del capítulo") == " (principio del capítulo)" and escribir._donde("") == ""


def test_barrera_entero():
    entrada = [{"texto": "uno dos tres cuatro cinco seis siete ocho nueve diez", "pagina": "3", "marca": "entero"}]
    avisos = []
    salida = escribir.barrera_entero(entrada, [{"origen": [0], "texto": "uno dos tres", "pagina": "3", "marca": "",
                                                "duda_dictado": ""}], avisos)
    assert salida[0]["texto"] == entrada[0]["texto"] and salida[0]["marca"] == "entero" and avisos


# ---------- la noche, de punta a punta: PDF ----------

def test_pdf_capitulo_cerrado_ampliacion_inactividad_y_mapa(boveda, zot, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Ética a Nicómaco - Aristóteles"
    padre = zot.pdf("ABCD1234", libro, 14, ultima=16)  # va por la página 17 (desde 0: 16)
    zot.subrayado(padre, "S1", "La virtud es un término medio.", 5, "#ff6666")
    zot.subrayado(padre, "S2", "Pasaje bonito que se queda entero tal cual sin recortar nada.", 6, comentario="entero")
    zot.subrayado(padre, "S3", "Comentario mío", 7, comentario="esto me suena a Confucio")
    zot.subrayado(padre, "S4", "Del capítulo dos.", 16)
    api_ = APIFalsa({
        "ficha": lambda p: {"autores": ["Aristóteles"], "editorial": "Gredos", "paginas": 300, "anio": 2000,
                            "rama": "filosofia", "tags": ["etica"], "fuente": "https://x"},
        "cap": lambda p: respuesta_capitulo(3, ideas=6, subrayados=[
            {"origen": [0], "texto": "La virtud es un término medio.", "pagina": "6", "marca": "estrella", "duda_dictado": ""},
            {"origen": [1], "texto": "Pasaje bonito.", "pagina": "7", "marca": "", "duda_dictado": ""},
            {"origen": [2], "texto": "Comentario mío.", "pagina": "8", "marca": "", "duda_dictado": ""}],
            apuntes=[{"apunte": 0, "decision": "respuesta", "idea": "", "respuesta": "Sí: el justo medio confuciano."}]),
        "mapa": lambda p: {"idea_principal": "La felicidad es actividad virtuosa.", "mermaid": "mindmap\n  root((Ética))"},
    })
    # Noche 1: ficha nueva + capítulo 1 (avance 16 > fin del cap. 1 = 13); el 2 espera.
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ficha = libros.buscar(cfg, libro)
    assert ficha and "zotero://open-pdf/library/items/ABCD1234" in ficha.read_text(encoding="utf-8")
    peticiones = api_.creados[0]
    assert sorted(r["custom_id"].split("-")[0] for r in peticiones) == ["cap", "ficha"]
    cap = next(r for r in peticiones if r["custom_id"].startswith("cap"))
    contenido = cap["params"]["messages"][0]["content"]
    assert "[1] [entero] Pasaje bonito" in contenido and "Del capítulo dos" not in contenido
    assert "Texto de la pagina 6" in contenido  # el texto real del capítulo
    assert "esto me suena a Confucio" in contenido  # el comentario es un apunte
    assert cap["params"]["system"][0]["cache_control"]["ttl"] == "1h"
    assert "Regla común" in cap["params"]["system"][0]["text"]  # secciones de la guía
    e = estado.cargar(cfg.estado)
    assert e["libros"][libro]["en_vuelo"] == ["c01"] and len(e["lotes"]) == 1

    # Noche 1, 23:30: recoger y escribir.
    envejecer(ficha)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    texto = ficha.read_text(encoding="utf-8")
    assert "### Capítulo 1 — Primero" in texto and "^c01-s01" in texto
    assert "[entero] Pasaje bonito que se queda entero tal cual sin recortar nada." in texto  # barrera
    assert "**Feedback:**" in texto and "Puede faltar: El ejemplo del arquero (p. 12)" in texto
    assert "*Tu apunte:* (p. 8) esto me suena a Confucio" in texto
    assert "**Sobre tus apuntes:**" in texto
    props = notas.leer(ficha).props
    assert props["editorial"] == "Gredos" and props["rama"] == "filosofia" and props["avance"] == "17"
    ideas = sorted(p.stem for p in cfg.dir_ideas.glob("*.md"))
    assert len(ideas) == 4  # barrera: como mucho 4 de 6
    idea = notas.leer(cfg.dir_ideas / f"{ideas[0]}.md")
    assert idea.props["estado"] == "nueva" and idea.props["hecho_por"] == "api"
    assert idea.props["subrayados"] == [f"[[{ficha.stem}#^c01-s01]]"]
    e = estado.cargar(cfg.estado)
    assert e["libros"][libro]["en_vuelo"] == [] and set(e["libros"][libro]["vistas"]) == {"S1", "S2", "S3"}
    avisos = json.loads((cfg.dir_datos / "avisos.json").read_text(encoding="utf-8"))
    assert any("Capítulo 1" in a and "Huecos: El ejemplo del arquero (p. 12)" in a for a in avisos)

    # Noche 2: vuelve atrás y subraya en el cap. 1 → ampliación. El 2 sigue esperando.
    zot.subrayado(padre, "S5", "Un hueco que releí.", 9, fecha=hace(hours=2))
    api_.respuestas["cap"] = lambda p: respuesta_capitulo(1, ideas=1)
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ultima = api_.creados[-1]
    assert len(ultima) == 1 and "AMPLIACIÓN" in ultima[0]["params"]["messages"][0]["content"]
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    texto = ficha.read_text(encoding="utf-8")
    assert "*Ampliación (" in texto and "^c01-s04" in texto
    assert len(list(cfg.dir_ideas.glob("*.md"))) == 4  # ya había 4: la barrera no deja más

    # Noche 3: 8 días sin subrayar → se cierra el cap. 2 aunque no haya pasado de página.
    zot.con.execute("update items set dateAdded = ? where key like 'S%'", (hace(days=8),))
    zot.con.commit()
    api_.respuestas["cap"] = lambda p: respuesta_capitulo(1, ideas=1)
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert "c02" in json.dumps(api_.creados[-1][0]["params"]["messages"][0]["content"][:300], ensure_ascii=False)
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert "### Capítulo 2 — Segundo" in ficha.read_text(encoding="utf-8")

    # Noche 4: ha leído hasta el final y no subraya más → mapa del libro.
    zot.posicion("ABCD1234", 29)
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert api_.creados[-1][0]["custom_id"].startswith("mapa")
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    props = notas.leer(ficha).props
    texto = ficha.read_text(encoding="utf-8")
    assert props["procesado"] == "hecho" and props["estado"] == "leido" and "```mermaid" in texto
    assert "La felicidad es actividad virtuosa." in texto
    assert estado.cargar(cfg.estado)["libros"][libro]["terminado"]
    # Noche 5: nada más que hacer: no se llama a la API.
    n = len(api_.creados)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert len(api_.creados) == n


def test_tecnico_va_con_rama_tecnico(boveda, zot, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "El programador pragmático - David Thomas"
    padre = zot.pdf("TECN0001", libro, 13, ultima=20)
    zot.subrayado(padre, "T1", "DRY: no te repitas.", 6)
    api_ = APIFalsa({"ficha": lambda p: {"autores": ["David Thomas"], "editorial": "Anaya", "paginas": 400, "anio": 2020,
                                         "rama": "historia", "tags": [], "fuente": ""},
                     "cap": lambda p: respuesta_capitulo(1, ideas=1, rama_libro="")})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ficha = libros.buscar(cfg, libro)
    assert ficha.parent == cfg.dir_tecnicos and notas.leer(ficha).props["rama"] == "tecnico"
    cap = next(r for r in api_.creados[0] if r["custom_id"].startswith("cap"))
    assert "Libro técnico" in cap["params"]["messages"][0]["content"]
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert notas.leer(ficha).props["rama"] == "tecnico"  # la ficha no la cambia a «historia»
    idea = next(cfg.dir_ideas.glob("*.md"))
    assert notas.leer(idea).props["rama"] == "tecnico"


def test_epub_y_descargas_a_medias_no_se_procesan(boveda, zot, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    iid = zot.pdf("EPUB0001", "Python para análisis de datos - Wes McKinney", 13)
    zot.con.execute("update itemAttachments set path = 'storage:libro.epub', contentType = 'application/epub+zip' where itemID = ?", (iid,))
    zot.con.commit()
    zot.subrayado(iid, "E1", "algo", 3)
    api_ = APIFalsa()
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert api_.creados == []
    hoy = datetime.now().astimezone()
    assert "solo PDF" in (cfg.dir_registro / f"{hoy:%Y-%m-%d}.md").read_text(encoding="utf-8")


# ---------- papel ----------

def dictado(cfg, libro, cap, subs, fin=False, nombre=None):
    carpeta = cfg.dir_papel / notas.nombre_fichero(libro)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / (nombre or f"2026-11-29 1000 - cap {cap}.md")
    ruta.write_text(f"---\ntipo: dictado\nlibro: \"{libro}\"\ncapitulo: {cap}\ntitulo_capitulo: \"Título {cap}\"\n"
                    f"fin_libro: {'true' if fin else 'false'}\nfecha: 2026-11-29\n---\n" +
                    "\n".join(f"> {s}" for s in subs) + "\n", encoding="utf-8")
    return ruta


def test_papel_con_ficha_existente_y_capitulos_del_chat(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "De la brevedad de la vida - Séneca"
    ficha = cfg.dir_libros / f"{libro}.md"
    ficha.write_text("---\ncategories:\n  - \"[[Libros]]\"\nrama: filosofia\n---\n## Idea principal del libro\n\n\n"
                     "## Subrayados\n\n### Capítulo 7 — Boecio\n*Idea del capítulo:* fortuna.\n\n> Texto ^c07-s01\n\n"
                     "> Otro ^c07-s02\n\n\n## Mapa del libro\n\n", encoding="utf-8")
    envejecer(ficha)
    dictado(cfg, libro, 8, ["[estrella] Anselmo y el argumento ontológico. (p. 60)", "Tomás de Aquino. (p. 62)"])
    dictado(cfg, libro, 7, ["Lo que se me pasó de Boecio. (p. 55)"], nombre="2026-11-29 1100 - cap 7.md")
    api_ = APIFalsa({"cap": lambda p: respuesta_capitulo(2 if "Anselmo" in p["messages"][0]["content"] else 1, ideas=1)})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    contenidos = [r["params"]["messages"][0]["content"] for r in api_.creados[0]]
    assert len(contenidos) == 2 and not any(r["custom_id"].startswith("ficha") for r in api_.creados[0])
    amp = next(c for c in contenidos if "Lo que se me pasó" in c)
    assert "AMPLIACIÓN" in amp and "Lo ya escrito de este capítulo" in amp
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    texto = ficha.read_text(encoding="utf-8")
    assert texto.index("^c07-s03") < texto.index("### Capítulo 8")  # la ampliación va en su capítulo
    assert "### Capítulo 8 — Título 8" in texto and "^c08-s02" in texto
    assert texto.index("### Capítulo 8") < texto.index("## Mapa del libro")
    # Los dictados ya escritos no se vuelven a mandar.
    n = len(api_.creados)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert len(api_.creados) == n


def test_papel_libro_nuevo_y_fin_del_libro(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Cartas a Lucilio - Séneca"
    dictado(cfg, libro, 12, ["Último subrayado. (p. 200)"], fin=True)
    api_ = APIFalsa({"ficha": lambda p: {"autores": ["Séneca"], "editorial": "", "paginas": 0, "anio": 0,
                                         "rama": "filosofia", "tags": [], "fuente": ""},
                     "cap": lambda p: respuesta_capitulo(1, ideas=1),
                     "mapa": lambda p: {"idea_principal": "", "mermaid": "mindmap\n  root((Estoico))"}})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ficha = libros.buscar(cfg, libro)
    assert ficha and notas.leer(ficha).props["formato"] == "papel"
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert estado.cargar(cfg.estado)["libros"][libro]["pide_mapa"]
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert api_.creados[-1][0]["custom_id"].startswith("mapa")
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert notas.leer(ficha).props["procesado"] == "hecho"


def test_no_pisa_una_ficha_recien_editada(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Libro - Autor"
    ficha = cfg.dir_libros / f"{libro}.md"
    ficha.write_text("---\nrama: ciencia\n---\n## Subrayados\n\n## Mapa del libro\n", encoding="utf-8")
    envejecer(ficha)
    dictado(cfg, libro, 1, ["Uno. (p. 1)"])
    api_ = APIFalsa({"cap": lambda p: respuesta_capitulo(1, ideas=1)})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ficha.write_text(ficha.read_text(encoding="utf-8") + "\nEl lector está escribiendo.\n", encoding="utf-8")
    notas._PROPIAS.clear()
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    e = estado.cargar(cfg.estado)
    assert len(e["por_aplicar"]) == 1 and "^c01-s01" not in ficha.read_text(encoding="utf-8")
    envejecer(ficha)
    noche.ejecutar(cfg, cli=api_, telegram=tg)  # 15 minutos después: ahora sí, sin volver a pagar
    assert "^c01-s01" in ficha.read_text(encoding="utf-8") and len(api_.creados) == 1


def test_simular_no_manda_ni_escribe(boveda, zot, tg):
    cfg = boveda
    encender(cfg, capitulos=True, estudio=True, repaso=True)
    padre = zot.pdf("SIMU0001", "Libro - Autor", 14, ultima=20)
    zot.subrayado(padre, "X1", "algo", 6)
    api_ = APIFalsa()
    antes = sorted(p.as_posix() for p in cfg.boveda.rglob("*"))
    noche.ejecutar(cfg, simular=True, cli=api_, telegram=tg)
    assert api_.creados == [] and tg.enviados == []
    assert sorted(p.as_posix() for p in cfg.boveda.rglob("*")) == antes


def test_json_roto_se_aparta_y_no_se_paga_mas(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Libro - Autor"
    (cfg.dir_libros / f"{libro}.md").write_text("---\nrama: ciencia\n---\n## Subrayados\n", encoding="utf-8")
    envejecer(cfg.dir_libros)
    dictado(cfg, libro, 1, ["Uno."])
    api_ = APIFalsa({"cap": lambda p: {"esto": "no es el esquema"}})
    for _ in range(6):
        noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert len(api_.creados) == 2  # se reintenta una vez y luego se aparta
    hoy = datetime.now().astimezone()
    registro_ = (cfg.dir_registro / f"{hoy:%Y-%m-%d}.md").read_text(encoding="utf-8")
    assert "JSON inválido" in registro_ and "apartado tras 2 fallos" in registro_
    assert "^c01" not in (cfg.dir_libros / f"{libro}.md").read_text(encoding="utf-8")
    assert any("No se pudo procesar" in a for a in json.loads((cfg.dir_datos / "avisos.json").read_text(encoding="utf-8")))


# ---------- estudio y repaso ----------

def test_estudio_tarjetas_repaso_y_bot(boveda, zot, tg):
    cfg = boveda
    encender(cfg, estudio=True, repaso=True)
    tema = zot.pdf("EST00001", "Tema 1. Introducción a Python", 10)
    zot.subrayado(tema, "D1", "Python es un lenguaje interpretado.", 3)
    zot.subrayado(tema, "D2", "Tipado dinámico.", 4)
    # Una idea en «lista» entra en el repaso; una en «borrador», no.
    for t, est_ in (("Ser sabio es saber lo que no sabes", "lista"), ("Otra idea en borrador", "borrador")):
        (cfg.dir_ideas / f"{t}.md").write_text(f"---\nestado: {est_}\nrama: filosofia\n---\nTexto de {t}.\n\n"
                                               "## Pregunta\n¿Por qué?\n\n## Respuesta\nPorque sí.\n", encoding="utf-8")
    envejecer(cfg.boveda)
    api_ = APIFalsa({
        "estudio": lambda p: {"tarjetas": [{"pregunta": "¿Qué tipo de lenguaje es Python?", "respuesta": "Interpretado.",
                                         "pagina": "4"}]},
        "test": lambda p: {"preguntas": [{"id": i, "pregunta": f"Test de {i}", "opciones": ["a", "b", "c", "d"],
                                          "correcta": 2, "explicacion": "Porque c."}
                                         for i in json.loads(p["messages"][0]["content"]) and
                                         [x["id"] for x in json.loads(p["messages"][0]["content"])]]},
        "directa": lambda p: {"nota": "bien", "comentario": "Lo esencial está."},
    })
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    trabajos = sorted(r["custom_id"].split("-")[0] for r in api_.creados[0])
    assert trabajos == ["estudio", "test"]
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    tarjetas = (cfg.dir_estudio / "Tarjetas" / "Python.md").read_text(encoding="utf-8")
    assert "<!-- id: estudio-EST00001-01 -->" in tarjetas and "## Tema 1. Introducción a Python" in tarjetas
    # Siguiente noche: la tarjeta entra en el banco y pide su test.
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    banco = repaso.cargar(cfg)
    assert set(banco["items"]) == {"idea:Ser sabio es saber lo que no sabes", "estudio:estudio-EST00001-01"}
    assert all(v["test"] for v in banco["items"].values())
    assert estado.cargar(cfg.estado)["estudio"]["vistas"] == ["D1", "D2"]

    # El repaso por Telegram: test con botones.
    tg.enviados.clear()
    datos = bot._cargar(cfg)
    rnd = __import__("random").Random(1)
    bot.Repaso(cfg, tg, datos, api_, rnd).empezar()
    assert "Pregunta 1/2" in tg.enviados[-1] and tg.enviados[-1].botones
    actual = datos["sesion"]["actual"]
    letra = bot.LETRAS[actual["correcta"]]
    bot.atender(cfg, tg, {"callback_query": {"id": "1", "data": f"r:{letra}", "message": {"chat": {"id": 111}}}},
                datos, api_, rnd)
    assert any("✅ Bien" in m for m in tg.enviados)
    banco = repaso.cargar(cfg)
    assert banco["items"][actual["id"]]["repasos"] == 1
    # Segunda pregunta (también test la primera vez); se contesta mal.
    actual = datos["sesion"]["actual"]
    mala = bot.LETRAS[(actual["correcta"] + 1) % 4]
    bot.atender(cfg, tg, {"callback_query": {"id": "2", "data": f"r:{mala}", "message": {"chat": {"id": 111}}}},
                datos, api_, rnd)
    assert any("❌ Era la" in m for m in tg.enviados)
    assert "Repaso hecho: 1 de 2 bien" in tg.enviados[-1] and datos["sesion"] is None

    # Abierta: la corrige Sonnet; si la API falla, el lector se pone la nota.
    iid = actual["id"]
    datos["sesion"] = {"cola": [], "total": 1, "hechas": 0, "bien": 0, "actual": {"id": iid, "modo": "abierta"}}
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "Porque es interpretado"}}, datos, api_, rnd)
    assert "Bien. Lo esencial está." in tg.enviados[-2] and api_.directas
    datos["sesion"] = {"cola": [], "total": 1, "hechas": 0, "bien": 0, "actual": {"id": iid, "modo": "abierta"}}

    def falla(kw):
        raise RuntimeError("sin API")

    api_.respuestas["directa"] = falla
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "no lo sé"}}, datos, api_, rnd)
    assert "¿Qué tal te ha ido?" in tg.enviados[-1] and datos["sesion"]["actual"]["modo"] == "autonota"
    bot.atender(cfg, tg, {"callback_query": {"id": "3", "data": "n:dificil", "message": {"chat": {"id": 111}}}},
                datos, api_, rnd)
    assert repaso.cargar(cfg)["items"][iid]["repasos"] == 3


def test_examen_y_resumen_por_telegram(boveda, zot, tg):
    cfg = boveda
    encender(cfg, estudio=True)
    (cfg.dir_estudio / "Tarjetas").mkdir(parents=True)
    (cfg.dir_estudio / "Tarjetas" / "Python.md").write_text("## Tema 1\n\n<!-- id: estudio-X-01 -->\n**P:** ¿a?\n**R:** b\n",
                                                        encoding="utf-8")
    datos = bot._cargar(cfg)
    r = bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "/examen pyth 2099-01-20"}}, datos)
    assert "Modo examen: Python" in r and datos["examenes"]["Python"] == "2099-01-20"
    r = bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "/resumen python"}}, datos)
    assert "esta noche" in r
    bot._guardar(cfg, datos)
    tema = zot.pdf("EST00002", "Tema 2. Sintaxis", 10)
    zot.subrayado(tema, "R1", "Las listas son mutables.", 2)
    api_ = APIFalsa({"estudio": lambda p: {"tarjetas": []}, "resumen": lambda p: {"markdown": "## Tema 2\nListas."}})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert any(r["custom_id"].startswith("resumen") for r in api_.creados[0])
    assert bot._cargar(cfg)["pedidos"] == []
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert list((cfg.dir_estudio / "Resúmenes").glob("Resumen - Python - *.md"))


def test_aviso_de_la_mañana_y_repaso_programado(boveda, tg):
    cfg = boveda
    encender(cfg, repaso=True)
    estado.añadir_avisos(cfg, ["📖 Libro — Capítulo 1\nHuecos: x (p. 3)"])
    datos = bot._cargar(cfg)
    temprano = datetime(2026, 11, 29, 7, 0).astimezone()
    bot.programado(cfg, tg, datos, temprano)
    assert tg.enviados == []
    bot.programado(cfg, tg, datos, temprano.replace(hour=9))
    assert "Lo que hizo el robot" in tg.enviados[0] and "Huecos: x (p. 3)" in tg.enviados[0]
    bot.programado(cfg, tg, datos, temprano.replace(hour=10))
    assert len(tg.enviados) == 1  # una vez al día
    bot.programado(cfg, tg, datos, temprano.replace(hour=21))
    assert datos["ultimo_repaso"] == "2026-11-29"  # sin preguntas, no molesta
    assert len(tg.enviados) == 1


def test_bot_ignora_otros_chats_y_pausa(boveda, tg):
    cfg = boveda
    datos = bot._cargar(cfg)
    assert bot.atender(cfg, tg, {"message": {"chat": {"id": 999}, "text": "/pausa"}}, datos) is None
    assert not cfg.pausa.exists()
    assert "pausa" in bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "/pausa"}}, datos)
    assert cfg.pausa.exists()
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "/seguir"}}, datos)
    assert not cfg.pausa.exists()


def test_capitulos_de_la_misma_noche_en_el_orden_del_libro(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Libro - Autor"
    ficha = cfg.dir_libros / f"{libro}.md"
    ficha.write_text("---\nrama: ciencia\n---\n## Subrayados\n\n\n## Mapa del libro\n", encoding="utf-8")
    envejecer(ficha)
    dictado(cfg, libro, 3, ["Del tres."], nombre="a.md")
    dictado(cfg, libro, 2, ["Del dos."], nombre="b.md")
    dictado(cfg, libro, "intro", ["De la intro."], nombre="c.md")
    api_ = APIFalsa({"cap": lambda p: respuesta_capitulo(1, ideas=0)})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    texto = ficha.read_text(encoding="utf-8")
    assert texto.index("### Introducción") < texto.index("### Capítulo 2") < texto.index("### Capítulo 3")


def test_estados_de_las_ideas(boveda, tg):
    """nueva → (el lector) lista → el robot la amplía → borrador (pausada en el repaso, sin perder
    el progreso) · descartada: ni se amplía, ni repaso, ni se vuelve a proponer."""
    cfg = boveda
    encender(cfg, capitulos=True, repaso=True)
    libro = "Libro - Autor"
    ficha = cfg.dir_libros / f"{libro}.md"
    ficha.write_text("---\nrama: ciencia\n---\n## Subrayados\n\n\n## Mapa del libro\n", encoding="utf-8")
    for t, est_ in (("La idea lista", "lista"), ("La idea descartada", "descartada")):
        (cfg.dir_ideas / f"{t}.md").write_text(f"---\nestado: {est_}\nrama: ciencia\n---\nTexto.\n\n"
                                               "## Pregunta\n¿Por qué?\n\n## Respuesta\nPorque.\n", encoding="utf-8")
    envejecer(cfg.boveda)
    banco = repaso.cargar(cfg)
    repaso.sincronizar(cfg, banco)
    assert set(banco["items"]) == {"idea:La idea lista"}
    banco["items"]["idea:La idea lista"]["repasos"] = 3
    repaso.guardar(cfg, banco)
    dictado(cfg, libro, 1, ["Uno."])
    amplia = [{"accion": "ampliar", "ampliar_idea": t, "titulo": t, "texto": f"Más sobre {t}.", "pregunta": "",
               "respuesta": "", "conceptos": [], "autores": [], "relacionadas": [], "subrayados": [0], "rama": ""}
              for t in ("La idea lista", "La idea descartada")]
    api_ = APIFalsa({"cap": lambda p: dict(respuesta_capitulo(1, ideas=0), ideas=amplia),
                     "test": lambda p: {"preguntas": []}})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    contenido = api_.creados[0][0]["params"]["messages"][0]["content"]
    assert "Ideas que el lector ha descartado" in contenido and "- La idea descartada" in contenido
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    lista = notas.leer(cfg.dir_ideas / "La idea lista.md")
    assert lista.props["estado"] == "borrador" and "Más sobre La idea lista." in lista.texto
    desc = notas.leer(cfg.dir_ideas / "La idea descartada.md")
    assert desc.props["estado"] == "descartada" and "Más sobre" not in desc.texto
    it = repaso.cargar(cfg)["items"]["idea:La idea lista"]
    assert it["pausada"] and it["repasos"] == 3  # en pausa, sin perder el progreso
    assert repaso.elegir(repaso.cargar(cfg), 6) == []


# ---------- punto 1: generar · punto 2: examen semanal ----------

def directas_por_esquema(**por_clave):
    """Respuesta falsa para las llamadas directas (sin lote), según el esquema pedido."""
    def f(kw):
        props = kw["output_config"]["format"]["schema"]["properties"]
        for clave, valor in por_clave.items():
            if clave in props:
                return valor(kw) if callable(valor) else valor
        raise AssertionError(f"esquema inesperado: {list(props)}")
    return f


def test_pregunta_de_generacion_y_tu_idea_en_la_ficha(boveda, tg):
    cfg = boveda
    encender(cfg, capitulos=True)
    libro = "Libro - Autor"
    ficha = cfg.dir_libros / f"{libro}.md"
    ficha.write_text("---\nrama: ciencia\n---\n## Subrayados\n\n\n## Mapa del libro\n", encoding="utf-8")
    envejecer(ficha)
    dictado(cfg, libro, 4, ["La luz tarda 8 minutos en llegar."])
    api_ = APIFalsa({"cap": lambda p: respuesta_capitulo(1, ideas=1),
                     "directa": directas_por_esquema(frase={"nota": "bien", "comentario": "Has dado con ella.",
                                                            "frase": "El Sol que vemos es de hace 8 minutos."})})
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert estado.leer_cola(cfg, "generacion")[0]["cap_id"] == "c04"
    datos = bot._cargar(cfg)
    bot.programado(cfg, tg, datos, datetime(2026, 11, 30, 9, 0).astimezone(), cli=api_)
    assert "Tienes 1 idea por revisar" in tg.enviados[0]
    assert "¿Cuál es la idea principal" in tg.enviados[-1] and "Capítulo 4" in tg.enviados[-1]
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "el sol q vemos es de hace 8 min"}}, datos, api_)
    assert "Has dado con ella" in tg.enviados[-1] and "La idea del robot: La idea del capítulo." in tg.enviados[-1]
    assert datos["generacion_actual"] is None
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    texto = ficha.read_text(encoding="utf-8")
    assert "*Idea del capítulo:* La idea del capítulo.\n*Tu idea:* El Sol que vemos es de hace 8 minutos." in texto
    assert estado.leer_cola(cfg, "frases") == []


def test_mas_abiertas_y_feynman_cuando_ya_se_sabe():
    import random
    it = {"tipo": "idea", "test": {"x": 1}, "repasos": 3, "card": {"stability": 20}}
    rnd = random.Random(0)
    modos = [repaso.modo(it, rnd) for _ in range(2000)]
    assert 0.6 < (modos.count("abierta") + modos.count("feynman")) / 2000 < 0.8
    assert modos.count("feynman") > 200
    it["card"]["stability"] = 2
    modos = [repaso.modo(it, rnd) for _ in range(2000)]
    assert 0.3 < (modos.count("abierta") + modos.count("feynman")) / 2000 < 0.5
    estudio_ = {"tipo": "tarjeta", "test": {"x": 1}, "repasos": 3, "card": {"stability": 20}}
    assert "feynman" not in [repaso.modo(estudio_, rnd) for _ in range(500)]


def test_examen_semanal_de_punta_a_punta(boveda, tg):
    cfg = boveda
    encender(cfg, repaso=True)
    ideas = [("Agustín explica el mal por la libertad", "Agustín - Libro A", "lista", "filosofia"),
             ("Boecio salva la libertad frente a Dios", "Boecio - Libro B", "lista", "filosofia"),
             ("Una idea sin revisar sobre la libertad", "Boecio - Libro B", "nueva", "filosofia"),
             ("Un técnico sobre libertad", "Técnico - Libro C", "lista", "tecnico")]
    for t, fuente, est_, rama in ideas:
        (cfg.dir_ideas / f"{t}.md").write_text(
            f"---\nestado: {est_}\nrama: {rama}\nconceptos:\n  - \"[[Libre albedrío]]\"\nfuente: \"[[{fuente}]]\"\n"
            f"subrayados:\n  - \"[[{fuente}#^c07-s01]]\"\n---\nTexto de {t}.\n\n## Pregunta\n¿Por qué?\n\n## Respuesta\nPorque.\n",
            encoding="utf-8")
    envejecer(cfg.boveda)
    banco = repaso.cargar(cfg)
    repaso.sincronizar(cfg, banco)
    repaso.guardar(cfg, banco)
    datos = bot._cargar(cfg)
    miercoles = datetime(2026, 12, 2, 8, 30).astimezone()
    bot.programado(cfg, tg, datos, miercoles)
    anuncio = next(m for m in tg.enviados if "Examen del sábado" in m)
    assert "«Libre albedrío» (filosofía)" in anuncio and "Agustín explica" in anuncio and "Boecio salva" in anuncio
    assert "Una idea sin revisar" not in anuncio and "Un técnico" not in anuncio  # solo «lista», sin técnicos
    assert "Agustín - Libro A, c07" in anuncio
    # Miércoles y jueves por la noche no se prepara; el viernes, sí.
    api_ = APIFalsa({"examen": lambda p: {
        "test": [{"pregunta": f"Test {k}", "opciones": ["a", "b", "c", "d"], "correcta": 1, "explicacion": "Por b.",
                  "idea": "Agustín explica el mal por la libertad"} for k in range(5)],
        "abiertas": [{"tipo": "relacionar", "pregunta": "¿En qué coinciden?", "respuesta": "En la libertad.",
                      "ideas": ["Agustín explica el mal por la libertad", "Boecio salva la libertad frente a Dios"]},
                     {"tipo": "feynman", "pregunta": "Explícale el libre albedrío a un niño", "respuesta": "Elegir.",
                      "ideas": ["Boecio salva la libertad frente a Dios"]}]},
        "test": lambda p: {"preguntas": []},
        "directa": directas_por_esquema(nota={"nota": "bien", "comentario": "Bien relacionado."})})
    import robot_conocimiento.noche as N
    original = N.ahora
    try:
        N.ahora = lambda: datetime(2026, 12, 3, 22, 30).astimezone()  # jueves
        noche.ejecutar(cfg, cli=api_, telegram=tg)
        assert not any(r["custom_id"].startswith("examen") for lote_ in api_.creados for r in lote_)
        N.ahora = lambda: datetime(2026, 12, 4, 22, 30).astimezone()  # viernes
        noche.ejecutar(cfg, cli=api_, telegram=tg)
        assert any(r["custom_id"].startswith("examen") for r in api_.creados[-1])
        N.ahora = lambda: datetime(2026, 12, 4, 23, 30).astimezone()
        noche.ejecutar(cfg, cli=api_, telegram=tg)
    finally:
        N.ahora = original
    assert examen.cargar(cfg)["actual"]["preguntas"]
    # Sábado a las 11: aún no; a las 12, el examen.
    tg.enviados.clear()
    bot.programado(cfg, tg, datos, datetime(2026, 12, 5, 11, 0).astimezone(), cli=api_)
    assert not any("Examen semanal" in m for m in tg.enviados)
    bot.programado(cfg, tg, datos, datetime(2026, 12, 5, 12, 5).astimezone(), cli=api_)
    assert any("Examen semanal: «Libre albedrío»" in m for m in tg.enviados)
    for k in range(5):
        letra = "B" if k < 4 else "A"
        bot.atender(cfg, tg, {"callback_query": {"id": str(k), "data": f"x:{letra}", "message": {"chat": {"id": 111}}}},
                    datos, api_)
    assert "relaciona" in tg.enviados[-1]
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "Los dos defienden la libertad"}}, datos, api_)
    assert "explícaselo a alguien de 10 años" in tg.enviados[-1]
    assert "FEYNMAN" not in api_.directas[-1]["messages"][0]["content"] and "RELACIONAR" in api_.directas[-1]["messages"][0]["content"]
    bot.atender(cfg, tg, {"message": {"chat": {"id": 111}, "text": "Es poder elegir"}}, datos, api_)
    assert "FEYNMAN" in api_.directas[-1]["messages"][0]["content"]
    fin = tg.enviados[-1]
    assert "Examen «Libre albedrío»: 6 de 7" in fin and "Agustín explica" in fin
    d = examen.cargar(cfg)
    assert d["actual"]["hecho"] and d["historial"][0]["puntos"] == 6
    banco = repaso.cargar(cfg)
    assert banco["items"]["idea:Boecio salva la libertad frente a Dios"]["repasos"] == 2  # cuenta para el repaso
    # El examen no se repite.
    n = len(tg.enviados)
    bot.programado(cfg, tg, datos, datetime(2026, 12, 5, 13, 0).astimezone(), cli=api_)
    assert len(tg.enviados) == n


# ---------- fase 2: mantenimiento ----------

def test_mantenimiento(boveda, tg):
    cfg = boveda
    encender(cfg, mantenimiento=True)
    mapas = cfg.boveda / "30 Conocimiento" / "Mapas"
    mapas.mkdir(parents=True)
    (mapas / "Mapa de Filosofía.md").write_text(
        "---\nrama: filosofia\n---\nIntro.\n\n## Cómo vivir bien\n[[Virtud]]\n\n## Pensadores\n[[Sócrates]]\n\n"
        "## Todos los conceptos de esta rama\n![[Ramas.base]]\n", encoding="utf-8")
    (cfg.dir_conceptos / "Virtud.md").write_text(
        "---\naliases: [Areté]\n---\nExcelencia.\n\n## Qué dice cada autor\n<!-- api:que-dice-cada-autor -->\n<!-- api:fin -->\n\n"
        "## Relacionados\nMapa: [[Mapa de Filosofía]]\n- [[Felicidad]]\n\n## Mapa conceptual\n\n\n## Ideas sobre este concepto\n",
        encoding="utf-8")
    (cfg.dir_conceptos / "Felicidad.md").write_text(
        "---\nrama: filosofia\n---\nVivir bien.\n\n## Qué dice cada autor\nLo escribió el lector.\n\n## Relacionados\n"
        "Mapa: [[Mapa de Filosofía]]\n\n## Mapa conceptual\n", encoding="utf-8")

    def idea(t, fuente, conceptos, texto, estado_="nueva"):
        (cfg.dir_ideas / f"{t}.md").write_text(
            f"---\nestado: {estado_}\nrama: filosofia\nconceptos:\n" + "".join(f"  - \"[[{c}]]\"\n" for c in conceptos) +
            f"fuente: \"[[{fuente}]]\"\n---\n{texto}\n\n## Pregunta\n¿?\n\n## Respuesta\n.\n", encoding="utf-8")

    idea("El argumento ontológico", "Séneca - L", ["Argumento ontológico"], "[[Anselmo de Canterbury]] dice algo.")
    idea("La virtud griega", "Séneca - L", ["virtud"], "La [[Areté]] es la [[virtud]] y [[Cosa rara]].")
    for k in range(5):
        idea(f"Virtud de Séneca {k}", "Séneca - M", ["Virtud"], "Texto.")
    idea("Una descartada", "X - Y", ["Concepto descartado"], "Nada.", "descartada")
    envejecer(cfg.boveda)
    llamadas = []

    def criba(kw):
        llamadas.append(kw)
        return {"nombres": [
            {"nombre": "Argumento ontológico", "tipo": "concepto", "sinonimo_de": ""},
            {"nombre": "Anselmo de Canterbury", "tipo": "persona", "sinonimo_de": ""},
            {"nombre": "Cosa rara", "tipo": "otro", "sinonimo_de": ""}]}
    api_ = APIFalsa({
        "directa": directas_por_esquema(nombres=criba),
        "mant": lambda p: {"conceptos": [{"nombre": "Argumento ontológico", "definicion": "Demostrar a Dios desde su idea.",
                                          "aliases": ["Prueba ontológica"], "rama": "filosofia",
                                          "tema_mapa": "Dios y la razón", "relacionados": ["Virtud", "No existe"]}],
                           "autores": [{"nombre": "Anselmo de Canterbury", "quien_es": "Arzobispo (1033-1109).",
                                        "aliases": ["Anselmo"], "historico": True, "rama": "filosofia"}]},
        "quedice": lambda p: {"conceptos": [{"concepto": "Virtud", "posturas": [
            {"autor": "Aristóteles", "postura": "Término medio."}, {"autor": "Séneca", "postura": "Lo único bueno."}],
            "coinciden": "Los dos la ven como el centro de la vida buena."}]},
    })
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    # Gratis: enlaces corregidos (mayúsculas y sinónimo), relacionados recíprocos, rama, Canvas.
    t = (cfg.dir_ideas / "La virtud griega.md").read_text(encoding="utf-8")
    assert '"[[Virtud]]"' in t and "[[Virtud|Areté]]" in t and "[[Virtud|virtud]]" in t
    assert "- [[Virtud]]" in (cfg.dir_conceptos / "Felicidad.md").read_text(encoding="utf-8")
    virtud = notas.leer(cfg.dir_conceptos / "Virtud.md")
    assert virtud.props["rama"] == "filosofia" and "![[Virtud.canvas]]" in virtud.texto
    lienzo = json.loads((cfg.dir_conceptos / "Virtud.canvas").read_text(encoding="utf-8"))
    assert len(lienzo["nodes"]) == 7 and len(lienzo["edges"]) == 6
    # La criba (Haiku, directa) y el lote: conceptos, pensadores y «Qué dice cada autor».
    assert llamadas and "Concepto descartado" not in llamadas[0]["messages"][0]["content"]
    trabajos = sorted(r["custom_id"].split("-")[0] for r in api_.creados[0])
    assert trabajos == ["mant", "quedice"]
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    ao = notas.leer(cfg.dir_conceptos / "Argumento ontológico.md")
    assert ao.props["aliases"] == ["Prueba ontológica"] and "Mapa: [[Mapa de Filosofía]]" in ao.texto
    assert "- [[Virtud]]" in ao.texto and "No existe" not in ao.texto
    anselmo = notas.leer(cfg.dir_autores / "Anselmo de Canterbury.md")
    assert anselmo.props["tags"] == ["personaje-historico"]
    mapa = (mapas / "Mapa de Filosofía.md").read_text(encoding="utf-8")
    assert "## Dios y la razón\n[[Argumento ontológico]]" in mapa and "[[Sócrates]] · [[Anselmo de Canterbury]]" in mapa
    assert mapa.index("## Dios y la razón") < mapa.index("## Pensadores")
    virtud = (cfg.dir_conceptos / "Virtud.md").read_text(encoding="utf-8")
    assert "- **[[Séneca]]:** Lo único bueno." in virtud and "Coinciden y chocan" in virtud
    assert "Lo escribió el lector." in (cfg.dir_conceptos / "Felicidad.md").read_text(encoding="utf-8")
    # La noche siguiente: nada nuevo → ni criba ni lote; «Cosa rara» queda ignorada.
    n, c = len(api_.creados), len(llamadas)
    envejecer(cfg.boveda)
    noche.ejecutar(cfg, cli=api_, telegram=tg)
    assert len(api_.creados) == n and len(llamadas) == c
    assert "Cosa rara" in estado.cargar(cfg.estado)["mant"]["ignorados"]
    # La relación nueva también queda en los dos sentidos.
    assert "- [[Argumento ontológico]]" in (cfg.dir_conceptos / "Virtud.md").read_text(encoding="utf-8")
