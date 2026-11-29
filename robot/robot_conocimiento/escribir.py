"""Escribir en la bóveda lo que vuelve de la API, con las barreras del código.

Barreras (no son frases del prompt: las aplica este código):
- como mucho `max_ideas` ideas por capítulo, contando las que ya tenga;
- introducciones y prólogos sin ideas, salvo justificación;
- los subrayados `entero` se conservan completos (si el modelo los recorta, va el original);
- ideas de investigación sin `fuente_url` → no se escriben;
- títulos de idea válidos (sin caracteres prohibidos) y nunca se pisa una nota existente;
- `rama: tecnico` para las ideas de libros técnicos;
- los ids de bloque, los nombres de fichero y los enlaces los pone el código.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from . import libros, notas, peticiones
from .config import Config

DESCARTADA = "descartada"
INTRO = re.compile(r"\b(intro|introducci[oó]n|pr[oó]logo|prefacio|pre[aá]mbulo|nota de los autores)\b", re.I)


@dataclass
class Resultado:
    ideas: list[str] = field(default_factory=list)
    ampliadas: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)  # registro
    resumen: str = ""  # para el aviso de Telegram
    generacion: dict[str, Any] | None = None  # para preguntar al lector «¿cuál es la idea?»


def _parecido(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a.split(), b.split()).ratio()


def barrera_entero(entrada: list[dict[str, str]], subrayados: list[dict[str, Any]], avisos: list[str]) -> list[dict[str, Any]]:
    """Cada subrayado de entrada marcado `entero` tiene que salir completo."""
    salida = list(subrayados)
    for i, s in enumerate(entrada):
        if s.get("marca") != "entero":
            continue
        orig = s["texto"]
        usado = [o for o in salida if i in (o.get("origen") or [])]
        bien = any(len(o["texto"]) >= 0.9 * len(orig) and _parecido(orig, o["texto"]) >= 0.85 for o in usado)
        if bien:
            for o in usado:
                o["marca"] = "entero"
            continue
        avisos.append(f"Barrera «entero»: el pasaje [{i}] venía recortado; se pone el original.")
        nuevo = {"origen": [i], "texto": orig, "pagina": s.get("pagina", ""), "marca": "entero", "duda_dictado": ""}
        if usado:
            salida[salida.index(usado[0])] = nuevo
        else:
            pos = next((k for k, o in enumerate(salida) if min(o.get("origen") or [10 ** 6]) > i), len(salida))
            salida.insert(pos, nuevo)
    return salida


def _linea_subrayado(s: dict[str, Any], bloque_id: str) -> str:
    marca = (s.get("marca") or "").strip()
    texto = s["texto"].strip()
    pagina = f" (p. {s['pagina']})" if s.get("pagina") else ""
    duda = f" ⚠ duda de dictado: {s['duda_dictado']}" if s.get("duda_dictado") else ""
    return f"> {'[' + marca + '] ' if marca else ''}{texto}{pagina}{duda} ^{bloque_id}"


def _donde(pagina: str) -> str:
    """« (p. 45)» si es una página; « (principio del capítulo)» si es una descripción."""
    p = str(pagina or "").strip()
    if not p:
        return ""
    p = re.sub(r"^p(á|a)g(ina)?s?\.?\s*|^pp?\.\s*", "", p, flags=re.I).strip()
    return f" (p. {p})" if re.fullmatch(r"[\dIVXLCivxlc]+([-–—, ]+[\dIVXLCivxlc]+)*", p) else f" ({p})"


def _feedback(fb: dict[str, Any]) -> str:
    falta = "; ".join(f"{f['que']}" + _donde(f.get("pagina", "")) for f in fb.get("falta", []))
    partes = [fb.get("valoracion", "").strip()]
    if fb.get("cubre"):
        partes.append(f"Cubre: {fb['cubre'].strip()}")
    if falta:
        partes.append(f"Puede faltar: {falta}.")
    if fb.get("consejo"):
        partes.append(f"Consejo: {fb['consejo'].strip()}")
    return "**Feedback:** " + " ".join(p for p in partes if p)


def rama_de_idea(idea: dict[str, Any], rama_libro: str) -> str:
    """Cada idea lleva su rama; la del libro es la de partida. Barrera: si el libro
    es técnico, la idea es técnica; si no lo es, una idea nunca puede ser técnica."""
    if rama_libro == "tecnico":
        return "tecnico"
    propia = peticiones.rama_actual(str(idea.get("rama") or ""))
    if propia and propia != "tecnico" and propia in peticiones.RAMAS:
        return propia
    return rama_libro


def _idea_nota(cfg: Config, idea: dict[str, Any], ficha: Path, rama: str, refs: list[str],
               origen: str, duda: bool, hoy: str) -> str:
    props = {
        "categories": ["[[Ideas]]"],
        "rama": rama or None,
        "conceptos": [f"[[{c}]]" for c in idea.get("conceptos", []) if c.strip()],
        "fuente": f"[[{ficha.stem}]]",
        "subrayados": [f"[[{ficha.stem}#^{r}]]" for r in refs],
        "origen": origen,
        "estado": "nueva",
        "creado": hoy,
        "hecho_por": "api",
        "repaso_proximo": None,
    }
    if duda:
        props["duda_dictado"] = True
    existentes = {p.stem for p in cfg.dir_ideas.glob("*.md")} if cfg.dir_ideas.exists() else set()
    rel = [r for r in idea.get("relacionadas", []) if r in existentes]
    cuerpo = idea["texto"].strip()
    if idea.get("fuente_url"):
        cuerpo += f"\n\nFuente: [{idea.get('fuente_titulo') or idea['fuente_url']}]({idea['fuente_url']})"
    return (notas.frontmatter(props) + cuerpo + "\n\n## Pregunta\n" + idea["pregunta"].strip() +
            "\n\n## Respuesta\n" + idea["respuesta"].strip() + "\n\n## Visual (opcional)\n\n\n## Relacionadas\n" +
            "".join(f"- [[{r}]]\n" for r in rel))


def _ampliar_idea(cfg: Config, titulo: str, idea: dict[str, Any], ficha: Path, refs: list[str]) -> str | None:
    """Añade texto a una idea. Estados: `nueva` y `borrador` se quedan igual;
    `lista` pasa a `borrador` (hay que repasarla); `descartada` no se toca nunca.
    Devuelve un aviso si no se amplía (None si se amplía)."""
    ruta = cfg.dir_ideas / f"{titulo}.md"
    if not ruta.exists():
        return f"La idea a ampliar «{titulo}» no existe: se crea como nueva."
    nota = notas.leer(ruta)
    estado_ = str(nota.props.get("estado") or "nueva")
    if estado_ == DESCARTADA:
        return f"descartada:La idea «{titulo}» está descartada: no se amplía."
    texto = nota.texto
    i = texto.find("\n## Pregunta")
    añadido = "\n\n" + idea["texto"].strip()
    texto = (texto[:i].rstrip() + añadido + "\n" + texto[i:]) if i >= 0 else texto.rstrip() + añadido + "\n"
    subs = list(nota.props.get("subrayados") or []) + [f"[[{ficha.stem}#^{r}]]" for r in refs]
    cambios: dict[str, Any] = {"subrayados": subs}
    if estado_ == "lista":
        cambios["estado"] = "borrador"
    texto = notas.poner_props(texto, cambios)
    notas.escribir(ruta, texto, nota.mtime)
    return None


def capitulo(cfg: Config, meta: dict[str, Any], r: dict[str, Any], hoy: str | None = None) -> Resultado:
    """Escribe un capítulo (o una ampliación) en la ficha y sus ideas en `Ideas`."""
    hoy = hoy or date.today().isoformat()
    res = Resultado()
    libro, cap_id = meta["libro"], meta["cap_id"]
    ficha = libros.buscar(cfg, libro)
    if not ficha:
        raise RuntimeError(f"no encuentro la ficha de «{libro}»")
    nota = notas.leer(ficha)
    texto = nota.texto
    rama = str(nota.props.get("rama") or "")
    cambios_props: dict[str, Any] = {}
    if not rama and r.get("rama_libro"):
        rama = r["rama_libro"]
        cambios_props["rama"] = rama
    if meta.get("tecnico"):
        rama = "tecnico"
    escritos = libros.ids_en_ficha(texto)
    ampliacion = cap_id in escritos
    siguiente = escritos.get(cap_id, 0) + 1

    # Subrayados (con la barrera «entero») e ids de bloque.
    subrayados = barrera_entero(meta.get("entrada", []), r.get("subrayados", []), res.avisos)
    if meta.get("formato") == "pdf":
        for s in subrayados:  # en PDF el texto sale del libro: no hay dudas de dictado
            s["duda_dictado"] = ""
    ids = []
    lineas = []
    for k, s in enumerate(subrayados):
        bid = f"{cap_id}-s{siguiente + k:02d}"
        ids.append(bid)
        lineas.append(_linea_subrayado(s, bid))

    # Barreras de las ideas.
    ideas = list(r.get("ideas", []))
    ya = sum(1 for p in cfg.dir_ideas.glob("*.md") for s in (notas.leer(p).props.get("subrayados") or [])
             if f"#^{cap_id}-s" in str(s) and f"[[{ficha.stem}" in str(s)) if ampliacion and cfg.dir_ideas.exists() else 0
    max_ideas = int(cfg.sec("libros").get("max_ideas", 4))
    titulo_cap = r.get("titulo_capitulo") or meta.get("cap_titulo") or ""
    if (INTRO.search(cap_id) or INTRO.search(titulo_cap)) and ideas and not r.get("justificacion_ideas_introduccion", "").strip():
        res.avisos.append(f"Barrera «introducción»: {len(ideas)} idea(s) descartada(s).")
        ideas = []
    libres = max(0, max_ideas - (min(ya, max_ideas) if ampliacion else 0))
    if len(ideas) > libres:
        res.avisos.append(f"Barrera «como mucho {max_ideas} ideas»: se quedan {libres} de {len(ideas)}.")
        ideas = ideas[:libres]
    investigacion = []
    for idea in r.get("ideas_investigacion", []):
        if not str(idea.get("fuente_url", "")).startswith("http"):
            res.avisos.append(f"Barrera «fuente»: idea de investigación sin fuente descartada: «{idea.get('titulo')}».")
            continue
        investigacion.append(idea)

    # El bloque del capítulo en la ficha.
    duda_ids = {ids[k] for k, s in enumerate(subrayados) if s.get("duda_dictado")}
    if ampliacion:
        bloque = f"*Ampliación ({hoy}):*\n\n" + "\n\n".join(lineas)
        if meta.get("apuntes"):
            bloque += "\n\n" + "\n".join(f"*Tu apunte:* {a}" for a in meta["apuntes"])
        fb = r.get("feedback") or {}
        if fb.get("valoracion") or fb.get("falta"):
            bloque += "\n\n" + _feedback(fb)
        texto = libros.ampliar_bloque(texto, cap_id, bloque)
    else:
        cabecera = "### " + libros.titulo_bloque(cap_id, titulo_cap)
        bloque = cabecera + "\n*Idea del capítulo:* " + r.get("idea_capitulo", "").strip() + "\n\n" + "\n\n".join(lineas)
        if meta.get("apuntes"):
            bloque += "\n\n" + "\n".join(f"*Tu apunte:* {a}" for a in meta["apuntes"])
        bloque += "\n\n" + _feedback(r.get("feedback") or {})
        texto = libros.insertar_bloque(texto, bloque, meta.get("parte", ""))
    sobre = [a for a in r.get("apuntes", []) if a.get("respuesta") or a.get("idea")]
    if sobre:
        partes = []
        for a in sobre:
            que = {"idea": "sale la idea", "ampliar": "amplía", "respuesta": "", "nada": ""}[a["decision"]]
            idea = f"[[{notas.nombre_fichero(a['idea'])}]]" if a.get("idea") and a["decision"] in ("idea", "ampliar") else ""
            partes.append(" ".join(x for x in (f"{que} {idea}".strip() + ("." if idea else ""), a.get("respuesta") or "") if x).strip())
        texto = libros.ampliar_bloque(texto, cap_id, "**Sobre tus apuntes:** " + " · ".join(partes))
    if cambios_props:
        texto = notas.poner_props(texto, cambios_props)
    if meta.get("fin_libro"):
        texto = notas.poner_props(texto, {"procesado": "en-curso"})
    notas.escribir(ficha, texto, nota.mtime)

    # Las ideas.
    for idea in ideas:
        refs = [ids[k] for k in idea.get("subrayados", []) if 0 <= k < len(ids)]
        duda = any(r_ in duda_ids for r_ in refs)
        titulo = notas.nombre_fichero(idea.get("ampliar_idea") if idea["accion"] == "ampliar" else idea["titulo"])
        if idea["accion"] == "ampliar":
            aviso = _ampliar_idea(cfg, titulo, idea, ficha, refs)
            if aviso is None:
                res.ampliadas.append(titulo)
                continue
            if aviso.startswith("descartada:"):
                res.avisos.append(aviso.removeprefix("descartada:"))
                continue
            res.avisos.append(aviso)
            titulo = notas.nombre_fichero(idea["titulo"] or titulo)
            if titulo == notas.nombre_fichero(idea.get("ampliar_idea") or ""):
                continue
        ruta = cfg.dir_ideas / f"{titulo}.md"
        if not titulo or ruta.exists():
            res.avisos.append(f"La idea «{titulo}» ya existe: no se pisa.")
            continue
        notas.escribir(ruta, _idea_nota(cfg, idea, ficha, rama_de_idea(idea, rama), refs, "lectura", duda, hoy),
                       nueva=True)
        res.ideas.append(titulo)
    for idea in investigacion:
        titulo = notas.nombre_fichero(idea["titulo"])
        ruta = cfg.dir_ideas / f"{titulo}.md"
        if not titulo or ruta.exists():
            continue
        notas.escribir(ruta, _idea_nota(cfg, idea, ficha, rama_de_idea(idea, rama), [], "investigacion", False, hoy),
                       nueva=True)
        res.ideas.append(titulo)

    # La pregunta de generación de la mañana (no en ampliaciones ni introducciones).
    es_intro = bool(INTRO.search(cap_id) or INTRO.search(titulo_cap))
    if not ampliacion and not es_intro and r.get("idea_capitulo", "").strip():
        res.generacion = {"libro": libro, "cap_id": cap_id, "cap_titulo": libros.titulo_bloque(cap_id, titulo_cap),
                          "idea_robot": r["idea_capitulo"].strip(),
                          "subrayados": [x["texto"] for x in subrayados][:30], "fecha": hoy}

    # Resumen para Telegram.
    fb = r.get("feedback") or {}
    huecos = "; ".join(f"{f['que']}" + _donde(f.get("pagina", "")) for f in fb.get("falta", []))
    nombre = libros.titulo_bloque(cap_id, titulo_cap)
    lineas_aviso = [f"📖 {libro} — {nombre}" + (" (ampliación)" if ampliacion else "")]
    if res.ideas or res.ampliadas:
        lineas_aviso.append(f"Ideas nuevas: {len(res.ideas)}" + (f" · ampliadas: {len(res.ampliadas)}" if res.ampliadas else ""))
    if fb.get("valoracion"):
        lineas_aviso.append(f"Subrayado: {fb['valoracion']}")
    if huecos:
        lineas_aviso.append(f"Huecos: {huecos}")
    for a in sobre:
        if a.get("decision") == "respuesta" and a.get("respuesta"):
            lineas_aviso.append(f"Tu apunte: {a['respuesta']}")
    dudas = [s["duda_dictado"] for s in subrayados if s.get("duda_dictado")]
    if dudas:
        lineas_aviso.append("Dudas de dictado sin confirmar: " + "; ".join(dudas))
    res.resumen = "\n".join(lineas_aviso)
    return res


def ficha(cfg: Config, meta: dict[str, Any], r: dict[str, Any]) -> list[str]:
    """Completa los datos de una ficha nueva (solo los que estén vacíos)."""
    ruta = libros.buscar(cfg, meta["libro"])
    if not ruta:
        return [f"Ficha de «{meta['libro']}» no encontrada."]
    nota = notas.leer(ruta)
    p = nota.props
    cambios: dict[str, Any] = {}
    actuales = [a for a in (p.get("autor") or []) if notas.quitar_enlace(a)]
    if r.get("autores") and len(actuales) < len(r["autores"]):
        cambios["autor"] = [f"[[{a}]]" for a in r["autores"] if a.strip()]
    if r.get("editorial") and not p.get("editorial"):
        cambios["editorial"] = r["editorial"]
    if r.get("paginas") and not p.get("paginas"):
        cambios["paginas"] = int(r["paginas"])
    if not p.get("rama"):
        cambios["rama"] = "tecnico" if meta.get("tecnico") else r.get("rama")
    if r.get("tags") and not p.get("tags"):
        cambios["tags"] = r["tags"][:3]
    if cambios:
        notas.escribir(ruta, notas.poner_props(nota.texto, cambios), nota.mtime)
    return []


def mapa(cfg: Config, meta: dict[str, Any], r: dict[str, Any], hoy: str | None = None) -> None:
    hoy = hoy or date.today().isoformat()
    ruta = libros.buscar(cfg, meta["libro"])
    if not ruta:
        raise RuntimeError(f"no encuentro la ficha de «{meta['libro']}»")
    nota = notas.leer(ruta)
    texto = nota.texto
    bloque = "```mermaid\n" + r["mermaid"].strip().removeprefix("```mermaid").removesuffix("```").strip() + "\n```"
    if "## Mapa del libro" in texto:
        i = texto.index("## Mapa del libro") + len("## Mapa del libro")
        fin = re.compile(r"^## ", re.M).search(texto, i)
        fin = fin.start() if fin else len(texto)
        actual = texto[i:fin]
        if "```mermaid" in actual:
            bloque = None
        else:
            sin_comentario = re.sub(r"<!--.*?-->", "", actual, flags=re.S).strip()
            texto = texto[:i] + "\n" + (sin_comentario + "\n\n" if sin_comentario else "") + bloque + "\n\n\n" + texto[fin:]
    else:
        texto = texto.rstrip() + "\n\n## Mapa del libro\n" + bloque + "\n"
    if r.get("idea_principal") and "## Idea principal del libro" in texto:
        i = texto.index("## Idea principal del libro") + len("## Idea principal del libro")
        fin = re.compile(r"^## ", re.M).search(texto, i)
        actual = texto[i:fin.start() if fin else len(texto)].strip()
        if not actual:
            texto = texto[:i] + "\n" + r["idea_principal"].strip() + "\n\n\n" + texto[fin.start() if fin else len(texto):]
    cambios = {"procesado": "hecho", "estado": "leido"}
    if not nota.props.get("fecha_fin"):
        cambios["fecha_fin"] = hoy
    notas.escribir(ruta, notas.poner_props(texto, cambios), nota.mtime)


def tu_idea(cfg: Config, libro: str, cap_id: str, frase: str) -> bool:
    """Escribe la frase del lector («¿cuál es la idea?») bajo la idea del capítulo. False si no
    encuentra el capítulo; lanza notas.Pisaria si la ficha está ocupada."""
    ficha = libros.buscar(cfg, libro)
    if not ficha:
        return False
    nota = notas.leer(ficha)
    texto = nota.texto
    linea = f"*Tu idea:* {frase.strip()}"
    if linea in texto:
        return True
    m = None
    for m_ in re.finditer(rf"\^{re.escape(cap_id)}-s\d+\b", texto):
        m = m_
        break
    if not m:
        return False
    # La línea «*Idea del capítulo:*» del bloque de ese capítulo (la última antes de su primer id).
    i = texto.rfind("*Idea del capítulo:*", 0, m.start())
    if i < 0:
        return False
    fin = texto.find("\n", i)
    texto = texto[:fin] + "\n" + linea + texto[fin:]
    notas.escribir(ficha, texto, nota.mtime)
    return True
