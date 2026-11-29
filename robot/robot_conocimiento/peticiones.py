"""Las peticiones a la API: qué se manda a cada modelo y con qué esquema vuelve.

- La parte fija de cada trabajo (su prompt de `prompts/` y, en el capítulo, las secciones de
  la guía de la bóveda que mandan) va en `system` con la **caché de 1 hora**.
- La salida es **JSON con esquema** (`output_config.format`). El modelo propone; el script
  valida y escribe.
- La versión del prompt (un resumen de su texto) se apunta en `consumos.csv`.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import notas
from .config import Config
from .material import Entrada

# Las ramas: las de la app, en su orden, más «otros» (lo que aún no encaja) y
# «tecnico» (nunca va a la app). Una sola lista para la bóveda, el robot y la app.
RAMAS_APP = ["mente", "filosofia", "productividad", "finanzas", "cuerpo-salud", "historia", "ciencia"]
RAMAS = RAMAS_APP + ["otros", "tecnico"]
NOMBRE_RAMA = {"mente": "Mente", "filosofia": "Filosofía", "productividad": "Productividad",
               "finanzas": "Finanzas", "cuerpo-salud": "Cuerpo y salud", "historia": "Historia",
               "ciencia": "Ciencia", "otros": "Otros", "tecnico": "Técnico"}
# Valores antiguos: se leen como su rama nueva mientras dure el cambio.
RAMAS_ANTIGUAS = {"pensar-mejor": "mente", "sociedad": "otros"}


def rama_actual(rama: str) -> str:
    """La rama nueva de un valor (acepta los antiguos)."""
    rama = (rama or "").strip()
    return RAMAS_ANTIGUAS.get(rama, rama)
GUIA = "99 Sistema/Guía del sistema de conocimiento.md"
SECCIONES_GUIA = ["### Cómo subrayar", "### Al terminar cada capítulo", "### Libros técnicos",
                  "## 10. Guía de estilo"]


@dataclass
class Peticion:
    custom_id: str
    trabajo: str  # capitulo · ficha · mapa · test · estudio · resumen
    params: dict[str, Any]
    meta: dict[str, Any] = field(default_factory=dict)
    version: str = ""
    busquedas_max: int = 0


# ---------- esquemas (estrictos: todo obligatorio, nada de más) ----------

def _obj(props: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


S = {"type": "string"}
I = {"type": "integer"}
LS = {"type": "array", "items": S}
LI = {"type": "array", "items": I}

ESQUEMA_CAPITULO = _obj({
    "titulo_capitulo": S,
    "rama_libro": {"type": "string", "enum": RAMAS + [""]},
    "subrayados": {"type": "array", "items": _obj({
        "origen": LI, "texto": S, "pagina": S, "marca": S, "duda_dictado": S})},
    "idea_capitulo": S,
    "ideas": {"type": "array", "items": _obj({
        "accion": {"type": "string", "enum": ["nueva", "ampliar"]},
        "ampliar_idea": S, "titulo": S, "texto": S, "pregunta": S, "respuesta": S,
        "conceptos": LS, "autores": LS, "relacionadas": LS, "subrayados": LI,
        "rama": {"type": "string", "enum": RAMAS + [""]}})},
    "justificacion_ideas_introduccion": S,
    "ideas_investigacion": {"type": "array", "items": _obj({
        "titulo": S, "texto": S, "pregunta": S, "respuesta": S, "conceptos": LS,
        "fuente_url": S, "fuente_titulo": S, "rama": {"type": "string", "enum": RAMAS + [""]}})},
    "feedback": _obj({
        "valoracion": S, "cubre": S,
        "falta": {"type": "array", "items": _obj({"que": S, "pagina": S})},
        "consejo": S}),
    "apuntes": {"type": "array", "items": _obj({
        "apunte": I, "decision": {"type": "string", "enum": ["idea", "ampliar", "respuesta", "nada"]},
        "idea": S, "respuesta": S})},
    "fuentes": {"type": "array", "items": _obj({"url": S, "para": S})},
})

ESQUEMA_FICHA = _obj({"autores": LS, "editorial": S, "paginas": I, "anio": I,
                      "rama": {"type": "string", "enum": RAMAS}, "tags": LS, "fuente": S})
ESQUEMA_MAPA = _obj({"idea_principal": S, "mermaid": S})
ESQUEMA_TEST = _obj({"preguntas": {"type": "array", "items": _obj({
    "id": S, "pregunta": S, "opciones": LS, "correcta": I, "explicacion": S})}})
ESQUEMA_CORREGIR = _obj({"nota": {"type": "string", "enum": ["otra_vez", "dificil", "bien", "facil"]},
                         "comentario": S})
ESQUEMA_TARJETAS = _obj({"tarjetas": {"type": "array", "items": _obj({
    "pregunta": S, "respuesta": S, "pagina": S})}})
ESQUEMA_RESUMEN = _obj({"markdown": S})


# ---------- piezas comunes ----------

def prompt(cfg: Config, nombre: str) -> str:
    return (cfg.dir_prompts / f"{nombre}.md").read_text(encoding="utf-8")


def version(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:8]


def secciones_guia(cfg: Config) -> str:
    """Las secciones de la guía que mandan al cerrar un capítulo (leídas de la bóveda, así un
    cambio en la guía llega solo al robot)."""
    ruta = cfg.boveda / GUIA
    if not ruta.exists():
        return ""
    texto = ruta.read_text(encoding="utf-8")
    trozos = []
    for cabecera in SECCIONES_GUIA:
        i = texto.find(cabecera)
        if i < 0:
            continue
        nivel = len(cabecera.split(" ")[0])
        fin = re.compile(rf"^#{{1,{nivel}}} ", re.M).search(texto, i + len(cabecera))
        trozos.append(texto[i:fin.start() if fin else len(texto)].strip())
    return "\n\n".join(trozos)


def _sistema(texto: str) -> list[dict[str, Any]]:
    return [{"type": "text", "text": texto, "cache_control": {"type": "ephemeral", "ttl": "1h"}}]


def _busqueda(cfg: Config, usos: int) -> list[dict[str, Any]]:
    if usos <= 0:
        return []
    return [{"type": cfg.sec("busqueda").get("herramienta", "web_search_20260318"),
             "name": "web_search", "max_uses": usos}]


def contexto_boveda(cfg: Config) -> str:
    """Títulos de las ideas, conceptos (con sinónimos) y autores que ya existen."""
    ideas, descartadas = [], []
    for p in sorted(cfg.dir_ideas.glob("*.md")) if cfg.dir_ideas.exists() else []:
        (descartadas if str(notas.leer(p).props.get("estado") or "") == "descartada" else ideas).append(p.stem)
    conceptos = []
    if cfg.dir_conceptos.exists():
        for p in sorted(cfg.dir_conceptos.glob("*.md")):
            alias = notas.leer(p).props.get("aliases") or []
            conceptos.append(p.stem + (f" (también: {', '.join(map(str, alias))})" if alias else ""))
    autores = sorted(p.stem for p in cfg.dir_autores.glob("*.md")) if cfg.dir_autores.exists() else []
    return ("### Ideas que ya existen\n" + "\n".join(f"- {t}" for t in ideas) +
            ("\n\n### Ideas que el lector ha descartado (no las propongas otra vez ni las amplíes)\n" +
             "\n".join(f"- {t}" for t in descartadas) if descartadas else "") +
            "\n\n### Conceptos\n" + "\n".join(f"- {c}" for c in conceptos) +
            "\n\n### Autores\n" + ", ".join(autores) + "\n")


def ficha_resumida(texto: str, cap_id: str) -> str:
    """La ficha sin los subrayados: propiedades, idea principal e idea de cada capítulo
    (y, si es una ampliación, el bloque entero de ese capítulo)."""
    props, cuerpo, bruto = notas.separar(texto)
    cuerpo = re.sub(r"<!--.*?-->", "", cuerpo, flags=re.S)
    lineas = []
    for l in cuerpo.splitlines():
        if l.startswith("#") or l.startswith("*Idea del capítulo:*") or l.startswith("**Idea del capítulo:**"):
            lineas.append(l)
    resumen = f"---\n{bruto}\n---\n" + "\n".join(lineas)
    todas = cuerpo.splitlines()
    marca = f"^{cap_id}-s"
    con_id = [i for i, l in enumerate(todas) if marca in l]
    if con_id:
        inicio = con_id[0]
        while inicio > 0 and not re.match(r"^#{3,4} ", todas[inicio]):
            inicio -= 1
        fin = con_id[-1] + 1
        while fin < len(todas) and not re.match(r"^#{2,4} ", todas[fin]):
            fin += 1
        resumen += "\n\n## Lo ya escrito de este capítulo\n" + "\n".join(todas[inicio:fin])
    return resumen


def _polimatas(cfg: Config, props: dict[str, Any]) -> str:
    nombre = notas.quitar_enlace(props.get("polimatas"))
    if not nombre:
        return ""
    for ruta in (cfg.boveda / "40 Referencias").rglob(f"{nombre}.md"):
        return ruta.read_text(encoding="utf-8")[:40000]
    return ""


# ---------- capítulo ----------

def orden_capitulo(e: Entrada) -> list:
    """Para escribir los capítulos de una misma noche en el orden del libro."""
    if e.subrayados and e.subrayados[0].indice >= 0:
        return [0, min(s.indice for s in e.subrayados if s.indice >= 0)]
    m = re.search(r"(?:p(\d+)-)?(?:c(\d+)|(intro))", e.cap_id)
    if m:
        return [int(m.group(1) or 0), 0 if m.group(3) else int(m.group(2))]
    return [0, 0]


def capitulo(cfg: Config, n: int, e: Entrada, ficha: Path, max_ideas: int) -> Peticion:
    fijo = prompt(cfg, "capitulo")
    guia = secciones_guia(cfg)
    sistema = fijo + ("\n\n# Secciones de la guía\n\n" + guia if guia else "")
    texto_ficha = ficha.read_text(encoding="utf-8")
    props = notas.separar(texto_ficha)[0]
    partes = [f"# Libro: {e.libro}",
              f"Formato: {e.formato}. {'Libro técnico (rama tecnico): solo para el lector, nunca a la app.' if e.tecnico else ''}",
              f"Capítulo: {e.cap_id} — {e.cap_titulo or '(sin título)'}" + (f" · Parte: {e.parte}" if e.parte else ""),
              ("**AMPLIACIÓN:** el capítulo ya está escrito; solo se procesan los subrayados nuevos." if e.ampliacion
               else ""),
              f"Como mucho {max_ideas} ideas en total (nuevas + ampliar).",
              "\n## Ficha\n" + ficha_resumida(texto_ficha, e.cap_id),
              "\n## Subrayados\n" + "\n".join(
                  f"[{i}] " + (f"[{s.marca}] " if s.marca else "") + s.texto + (f" (p. {s.pagina})" if s.pagina else "")
                  for i, s in enumerate(e.subrayados)),
              ]
    if e.apuntes:
        partes.append("\n## Apuntes del lector\n" + "\n".join(f"[{i}] {a}" for i, a in enumerate(e.apuntes)))
    if e.dudas:
        partes.append("\n## Dudas del dictado (ya preguntadas al lector)\n" + "\n".join(f"- {d}" for d in e.dudas))
    pol = _polimatas(cfg, props)
    if pol:
        partes.append("\n## Resumen ajeno del libro (no es del lector: solo para contrastar)\n" + pol)
    if e.texto_capitulo:
        partes.append("\n## Texto del capítulo (PDF)\n" + e.texto_capitulo)
    partes.append("\n## La bóveda\n" + contexto_boveda(cfg))
    usos = int(cfg.sec("busqueda").get("max_usos_capitulo", 3))
    params = {
        "model": cfg.modelo("capitulo"),
        "max_tokens": 32000,
        "system": _sistema(sistema),
        "messages": [{"role": "user", "content": "\n".join(p for p in partes if p)}],
        "output_config": {"effort": cfg.sec("modelos").get("esfuerzo_capitulo", "high"),
                          "format": {"type": "json_schema", "schema": ESQUEMA_CAPITULO}},
        "tools": _busqueda(cfg, usos),
    }
    return Peticion(f"cap-{n}", "capitulo", params, version=version(sistema), busquedas_max=usos,
                    meta={"libro": e.libro, "cap_id": e.cap_id, "ampliacion": e.ampliacion,
                          "origen": e.origen, "claves": e.claves, "formato": e.formato,
                          "fin_libro": e.fin_libro, "tecnico": e.tecnico, "cap_titulo": e.cap_titulo,
                          "parte": e.parte, "orden": orden_capitulo(e),
                          "entrada": [{"texto": s.texto, "pagina": s.pagina, "marca": s.marca}
                                      for s in e.subrayados],
                          "apuntes": e.apuntes, "dudas": e.dudas})


def ficha(cfg: Config, n: int, libro: str, formato: str, tecnico: bool) -> Peticion:
    sistema = prompt(cfg, "ficha")
    usos = int(cfg.sec("busqueda").get("max_usos_ficha", 2))
    texto = f"Libro: {libro}\nFormato: {formato}\n" + ("Es un libro técnico (rama tecnico).\n" if tecnico else "")
    params = {
        "model": cfg.modelo("ficha"), "max_tokens": 4000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": texto}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA_FICHA}},
        "tools": _busqueda(cfg, usos),
    }
    return Peticion(f"ficha-{n}", "ficha", params, {"libro": libro, "tecnico": tecnico},
                    version(sistema), usos)


def mapa(cfg: Config, n: int, libro: str, ficha_ruta: Path) -> Peticion:
    sistema = prompt(cfg, "mapa")
    texto = ficha_ruta.read_text(encoding="utf-8")
    ideas = [p.stem for p in cfg.dir_ideas.glob("*.md")
             if notas.quitar_enlace(notas.leer(p).props.get("fuente")) == ficha_ruta.stem] \
        if cfg.dir_ideas.exists() else []
    contenido = (f"# {libro}\n\n## Ficha\n" + ficha_resumida(texto, "-") +
                 "\n\n## Ideas del libro\n" + "\n".join(f"- {t}" for t in ideas))
    params = {
        "model": cfg.modelo("capitulo"), "max_tokens": 8000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_MAPA}},
    }
    return Peticion(f"mapa-{n}", "mapa", params, {"libro": libro}, version(sistema))


# ---------- repaso y estudio ----------

def test(cfg: Config, n: int, items: list[dict[str, Any]]) -> Peticion:
    sistema = prompt(cfg, "test")
    contenido = json.dumps([{k: it[k] for k in ("id", "texto", "pregunta", "respuesta")} for it in items],
                           ensure_ascii=False, indent=1)
    params = {
        "model": cfg.modelo("repaso"), "max_tokens": 8000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA_TEST}},
    }
    return Peticion(f"test-{n}", "test", params, {"ids": [it["id"] for it in items]}, version(sistema))


def estudio_tarjetas(cfg: Config, n: int, asignatura: str, tema: str, subrayados: list[dict[str, str]],
                 existentes: list[str], claves: list[str]) -> Peticion:
    sistema = prompt(cfg, "estudio_tarjetas")
    contenido = (f"Asignatura: {asignatura}\nTema: {tema}\n\n## Subrayados nuevos\n" +
                 "\n".join(f"- {s['texto']} (p. {s['pagina']})" + (f" [comentario: {s['comentario']}]" if s.get('comentario') else "")
                           for s in subrayados) +
                 "\n\n## Tarjetas que ya existen\n" + "\n".join(f"- {p}" for p in existentes))
    params = {
        "model": cfg.modelo("estudio"), "max_tokens": 8000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_TARJETAS}},
    }
    return Peticion(f"estudio-{n}", "estudio", params, {"asignatura": asignatura, "tema": tema, "claves": claves},
                    version(sistema))


def estudio_resumen(cfg: Config, n: int, asignatura: str, contenido: str) -> Peticion:
    sistema = prompt(cfg, "estudio_resumen")
    params = {
        "model": cfg.modelo("resumen"), "max_tokens": 32000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": f"Asignatura: {asignatura}\n\n{contenido}"}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_RESUMEN}},
    }
    return Peticion(f"resumen-{n}", "resumen", params, {"asignatura": asignatura}, version(sistema))


def corregir(cfg: Config, item: dict[str, Any], respuesta: str, modo: str = "") -> dict[str, Any]:
    """Petición directa (sin lote) para corregir una respuesta abierta del repaso o del examen.
    `modo`: '' · 'FEYNMAN' · 'RELACIONAR'."""
    sistema = prompt(cfg, "corregir")
    contenido = ((f"{modo}\n" if modo else "") +
                 f"Pregunta: {item['pregunta']}\nRespuesta de referencia: {item['respuesta']}\n"
                 f"Texto: {item.get('texto', '')}\n\nRespuesta del lector: {respuesta}")
    return {
        "model": cfg.modelo("repaso"), "max_tokens": 2000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA_CORREGIR}},
    }


ESQUEMA_GENERACION = _obj({"nota": {"type": "string", "enum": ["otra_vez", "dificil", "bien", "facil"]},
                           "comentario": S, "frase": S})


def generacion(cfg: Config, g: dict[str, Any], frase: str) -> dict[str, Any]:
    """Petición directa: comparar la idea del capítulo del lector con la del robot."""
    sistema = prompt(cfg, "generacion")
    contenido = (f"Libro: {g['libro']}\nCapítulo: {g['cap_titulo']}\n"
                 f"Idea del capítulo (robot): {g['idea_robot']}\n\nSubrayados:\n" +
                 "\n".join(f"- {t}" for t in g.get("subrayados", [])[:30]) +
                 f"\n\nLa frase del lector: {frase}")
    return {
        "model": cfg.modelo("repaso"), "max_tokens": 2000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": ESQUEMA_GENERACION}},
    }


ESQUEMA_EXAMEN = _obj({
    "test": {"type": "array", "items": _obj({"pregunta": S, "opciones": LS, "correcta": I, "explicacion": S, "idea": S})},
    "abiertas": {"type": "array", "items": _obj({"tipo": {"type": "string", "enum": ["relacionar", "feynman"]},
                                                 "pregunta": S, "respuesta": S, "ideas": LS})},
})


def examen(cfg: Config, n: int, contenido: str, tema: str) -> Peticion:
    sistema = prompt(cfg, "examen")
    params = {
        "model": cfg.modelo("repaso"), "max_tokens": 12000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_EXAMEN}},
    }
    return Peticion(f"examen-{n}", "examen", params, {"tema": tema}, version(sistema))


ESQUEMA_CRIBA = _obj({"nombres": {"type": "array", "items": _obj({
    "nombre": S, "tipo": {"type": "string", "enum": ["concepto", "persona", "otro"]}, "sinonimo_de": S})}})
ESQUEMA_MANTENIMIENTO = _obj({
    "conceptos": {"type": "array", "items": _obj({"nombre": S, "definicion": S, "aliases": LS,
                                                  "rama": {"type": "string", "enum": RAMAS},
                                                  "tema_mapa": S, "relacionados": LS})},
    "autores": {"type": "array", "items": _obj({"nombre": S, "quien_es": S, "aliases": LS,
                                                "historico": {"type": "boolean"},
                                                "rama": {"type": "string", "enum": RAMAS}})},
})
ESQUEMA_QUE_DICE = _obj({"conceptos": {"type": "array", "items": _obj({
    "concepto": S, "posturas": {"type": "array", "items": _obj({"autor": S, "postura": S})}, "coinciden": S})}})


def mantenimiento(cfg: Config, n: int, contenido: str, nombres: list[str]) -> Peticion:
    sistema = prompt(cfg, "mantenimiento")
    params = {
        "model": cfg.modelo("capitulo"), "max_tokens": 16000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_MANTENIMIENTO}},
    }
    return Peticion(f"mant-{n}", "mantenimiento", params, {"nombres": nombres}, version(sistema))


def que_dice(cfg: Config, n: int, contenido: str, conceptos: dict[str, str]) -> Peticion:
    sistema = prompt(cfg, "que_dice")
    params = {
        "model": cfg.modelo("capitulo"), "max_tokens": 12000, "system": _sistema(sistema),
        "messages": [{"role": "user", "content": contenido}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA_QUE_DICE}},
    }
    return Peticion(f"quedice-{n}", "que_dice", params, {"huellas": conceptos}, version(sistema))


def json_de_respuesta(mensaje: Any) -> dict[str, Any]:
    """El JSON de la última parte de texto de una respuesta (con o sin ```)."""
    contenido = getattr(mensaje, "content", None) or (mensaje.get("content") if isinstance(mensaje, dict) else [])
    textos = []
    for b in contenido or []:
        tipo = getattr(b, "type", None) or (b.get("type") if isinstance(b, dict) else None)
        if tipo == "text":
            textos.append(getattr(b, "text", None) or b.get("text", ""))
    if not textos:
        raise ValueError("la respuesta no trae texto")
    t = textos[-1].strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        # A veces hay texto antes del JSON: se toma desde la primera llave.
        i = t.find("{")
        if i >= 0:
            return json.loads(t[i:])
        raise


ESQUEMAS = {"capitulo": ESQUEMA_CAPITULO, "ficha": ESQUEMA_FICHA, "mapa": ESQUEMA_MAPA, "test": ESQUEMA_TEST,
            "estudio": ESQUEMA_TARJETAS, "resumen": ESQUEMA_RESUMEN, "corregir": ESQUEMA_CORREGIR,
            "generacion": ESQUEMA_GENERACION, "examen": ESQUEMA_EXAMEN, "criba": ESQUEMA_CRIBA,
            "mantenimiento": ESQUEMA_MANTENIMIENTO, "que_dice": ESQUEMA_QUE_DICE}


def validar(obj: Any, esquema: dict[str, Any], ruta: str = "$") -> None:
    """Comprueba que el JSON cumple el esquema (tipos, obligatorios, enumerados). Lanza ValueError."""
    tipo = esquema.get("type")
    if tipo == "object":
        if not isinstance(obj, dict):
            raise ValueError(f"{ruta}: se esperaba un objeto")
        for clave in esquema.get("required", []):
            if clave not in obj:
                raise ValueError(f"{ruta}: falta «{clave}»")
        for clave, sub in esquema.get("properties", {}).items():
            if clave in obj:
                validar(obj[clave], sub, f"{ruta}.{clave}")
    elif tipo == "array":
        if not isinstance(obj, list):
            raise ValueError(f"{ruta}: se esperaba una lista")
        for i, x in enumerate(obj):
            validar(x, esquema.get("items", {}), f"{ruta}[{i}]")
    elif tipo == "string":
        if not isinstance(obj, str):
            raise ValueError(f"{ruta}: se esperaba texto")
    elif tipo == "boolean":
        if not isinstance(obj, bool):
            raise ValueError(f"{ruta}: se esperaba verdadero o falso")
    elif tipo == "integer":
        if not isinstance(obj, int) or isinstance(obj, bool):
            raise ValueError(f"{ruta}: se esperaba un entero")
    if "enum" in esquema and obj not in esquema["enum"]:
        raise ValueError(f"{ruta}: «{obj}» no es un valor válido")
