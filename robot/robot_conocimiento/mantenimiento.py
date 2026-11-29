"""Fase 2: el mantenimiento de la bóveda (cada noche, después de escribir los capítulos).

Lo que dice la guía («Mantenimiento periódico» y «Concepto»), repartido así:

**Por código, gratis:**
- los enlaces de las ideas (`conceptos` y `[[…]]` del texto) que no llevan a ninguna nota;
  si coinciden con una nota o un sinónimo (`aliases`) salvo mayúsculas o tildes, se corrige
  el enlace;
- `Relacionados` en los dos sentidos (solo se añaden líneas);
- la `rama` del concepto por mayoría de sus ideas, si está vacía;
- el Canvas (mapa conceptual) cuando un concepto pasa de 5 ideas: un borrador que el lector
  reorganiza;
- avisos en el registro: ideas sin concepto, conceptos sin mapa.

**Con modelos:**
- **Haiku** (directo, céntimos): criba los nombres sin nota: ¿concepto, persona u otra cosa?
  ¿sinónimo de un concepto que ya existe?
- **Opus `medium`** (en el lote): escribe los conceptos nuevos (definición, sinónimos, rama,
  tema del mapa, relacionados) y las notas de pensadores; y «Qué dice cada autor» cuando un
  concepto tiene ideas de dos libros o más (solo entre las marcas `<!-- api:… -->`: si el lector
  quita las marcas, esa sección ya no se toca).

Nunca se borra nada; las ideas descartadas no cuentan.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import notas, peticiones
from .config import Config

MAPAS = {r: f"Mapa de {peticiones.NOMBRE_RAMA[r]}" for r in peticiones.RAMAS if r != "tecnico"}
MARCA_INICIO = "<!-- api:que-dice-cada-autor -->"
MARCA_FIN = "<!-- api:fin -->"
ENLACE = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CANVAS_DESDE = 6  # «a partir de 5 ideas» → cuando pasa de 5


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().casefold()


@dataclass
class Boveda:
    conceptos: dict[str, Path] = field(default_factory=dict)
    autores: dict[str, Path] = field(default_factory=dict)
    nombres: dict[str, str] = field(default_factory=dict)  # normalizado → nombre real (todas las notas y aliases)
    ideas: list[dict[str, Any]] = field(default_factory=list)


def leer(cfg: Config) -> Boveda:
    b = Boveda()
    raiz = cfg.boveda
    for p in raiz.rglob("*.md"):
        if ".obsidian" in p.parts or ".git" in p.parts:
            continue
        b.nombres.setdefault(_norm(p.stem), p.stem)
    for p in sorted(cfg.dir_conceptos.glob("*.md")) if cfg.dir_conceptos.exists() else []:
        b.conceptos[p.stem] = p
        for a in notas.leer(p).props.get("aliases") or []:
            b.nombres.setdefault(_norm(str(a)), p.stem)
    for p in sorted(cfg.dir_autores.glob("*.md")) if cfg.dir_autores.exists() else []:
        b.autores[p.stem] = p
        for a in notas.leer(p).props.get("aliases") or []:
            b.nombres.setdefault(_norm(str(a)), p.stem)
    for p in sorted(cfg.dir_ideas.glob("*.md")) if cfg.dir_ideas.exists() else []:
        n = notas.leer(p)
        if str(n.props.get("estado") or "") == "descartada":
            continue
        b.ideas.append({
            "ruta": p, "titulo": p.stem, "rama": str(n.props.get("rama") or ""),
            "fuente": notas.quitar_enlace(n.props.get("fuente")),
            "conceptos": [notas.quitar_enlace(c) for c in n.props.get("conceptos") or [] if notas.quitar_enlace(c)],
            "enlaces": [m.group(1).strip() for m in ENLACE.finditer(n.cuerpo)],
            "texto": n.cuerpo.split("\n## ")[0].strip(),
        })
    return b


def _existe(b: Boveda, nombre: str) -> str | None:
    """El nombre real de la nota a la que lleva (salvo mayúsculas, tildes y sinónimos)."""
    return b.nombres.get(_norm(nombre))


def sin_nota(b: Boveda) -> dict[str, dict[str, Any]]:
    """{nombre: {"concepto": bool, "ideas": [títulos]}} de los enlaces que no llevan a nada."""
    r: dict[str, dict[str, Any]] = {}
    for i in b.ideas:
        for c in i["conceptos"]:
            if not _existe(b, c):
                r.setdefault(c, {"concepto": True, "ideas": []})["ideas"].append(i["titulo"])
        for e in i["enlaces"]:
            if not _existe(b, e):
                d = r.setdefault(e, {"concepto": False, "ideas": []})
                if i["titulo"] not in d["ideas"]:
                    d["ideas"].append(i["titulo"])
    return r


def corregir_enlaces(cfg: Config, b: Boveda) -> list[str]:
    """Enlaces que llevan a una nota solo salvo mayúsculas/tildes o por un sinónimo: se
    reescriben al nombre real (en el texto, como [[Real|lo que ponía]])."""
    avisos = []
    for i in b.ideas:
        cambios = {}
        for c in i["conceptos"]:
            real = _existe(b, c)
            if real and real != c:
                cambios[c] = real
        enlaces = {e: _existe(b, e) for e in i["enlaces"] if _existe(b, e) and _existe(b, e) != e}
        if not cambios and not enlaces:
            continue
        nota = notas.leer(i["ruta"])
        texto = nota.texto
        if cambios:
            nuevos = [f"[[{cambios.get(c, c)}]]" for c in i["conceptos"]]
            texto = notas.poner_props(texto, {"conceptos": list(dict.fromkeys(nuevos))})
        for viejo, real in enlaces.items():
            texto = re.sub(rf"\[\[{re.escape(viejo)}(\|[^\]]*)?\]\]",
                           lambda m: f"[[{real}{m.group(1) or '|' + viejo}]]", texto)
        try:
            notas.escribir(i["ruta"], texto, nota.mtime)
            avisos.append(f"Enlaces corregidos en «{i['titulo']}»: " +
                          ", ".join(f"{a} → {r}" for a, r in {**cambios, **enlaces}.items()))
        except notas.Pisaria:
            pass
    return avisos


# ---------- notas nuevas ----------

def nota_concepto(c: dict[str, Any]) -> str:
    props = {"categories": ["[[Conceptos]]"], "aliases": [a for a in c.get("aliases", []) if a.strip()],
             "rama": c.get("rama") or None, "hecho_por": "api"}
    mapa = MAPAS.get(peticiones.rama_actual(c.get("rama", "")))
    rel = "".join(f"- [[{r}]]\n" for r in c.get("relacionados", []) if r.strip())
    return (notas.frontmatter(props) + c["definicion"].strip() + "\n\n## Qué dice cada autor\n" +
            f"{MARCA_INICIO}\n{MARCA_FIN}\n\n\n## Relacionados\n" + (f"Mapa: [[{mapa}]]\n" if mapa else "Mapa: \n") + rel +
            "\n## Mapa conceptual\n\n\n## Ideas sobre este concepto\n![[Ideas de esta nota.base]]\n\n\n"
            "## Píldoras de la app sobre este concepto\n![[Píldoras app de esta nota.base]]\n")


def nota_autor(a: dict[str, Any]) -> str:
    props: dict[str, Any] = {"categories": ["[[Autores]]"], "aliases": [x for x in a.get("aliases", []) if x.strip()]}
    if a.get("historico"):
        props["tags"] = ["personaje-historico"]
    props["hecho_por"] = "api"
    return (notas.frontmatter(props) + a["quien_es"].strip() + "\n\n## Ideas sobre este autor\n"
            "![[Ideas de esta nota.base]]\n\n## Libros\n![[Libros de esta nota.base]]\n")


def poner_en_mapa(cfg: Config, rama: str, nombre: str, tema: str, pensador: bool = False) -> str | None:
    """Añade [[nombre]] bajo su tema en el mapa de la rama (crea el tema si no existe).
    Devuelve un aviso si no puede."""
    rama = peticiones.rama_actual(rama)
    mapa = MAPAS.get(rama)
    if not mapa:
        return f"«{nombre}»: rama «{rama}» sin mapa; no se coloca."
    ruta = cfg.boveda / "30 Conocimiento" / "Mapas" / f"{mapa}.md"
    if not ruta.exists():
        return f"No existe «{mapa}»."
    nota = notas.leer(ruta)
    texto = nota.texto
    if f"[[{nombre}]]" in texto:
        return None
    tema = "Pensadores" if pensador else (tema.strip() or "Sin colocar")
    cab = f"## {tema}"
    if cab in texto:
        i = texto.index(cab) + len(cab)
        fin = re.compile(r"^## ", re.M).search(texto, i)
        corte = fin.start() if fin else len(texto)
        bloque = texto[i:corte].rstrip()
        bloque = (bloque + " · " if bloque.strip() else "\n") + f"[[{nombre}]]"
        texto = texto[:i] + bloque + "\n\n" + texto[corte:]
    else:
        ancla = texto.find("## Pensadores") if not pensador and "## Pensadores" in texto else texto.find("## Todos los conceptos")
        nuevo = f"{cab}\n[[{nombre}]]\n\n"
        texto = (texto[:ancla] + nuevo + texto[ancla:]) if ancla >= 0 else texto.rstrip() + "\n\n" + nuevo
    notas.escribir(ruta, texto, nota.mtime)
    return None


# ---------- relacionados, rama, canvas ----------

def _relacionados(texto: str) -> list[str]:
    m = re.search(r"^## Relacionados\s*\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
    if not m:
        return []
    return [x.group(1).strip() for l in m.group(1).splitlines() if not l.startswith("Mapa:")
            for x in ENLACE.finditer(l)]


def _añadir_relacionado(texto: str, nombre: str) -> str:
    m = re.search(r"^## Relacionados\s*\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
    if not m:
        return texto.rstrip() + f"\n\n## Relacionados\n- [[{nombre}]]\n"
    bloque = m.group(1).rstrip() + f"\n- [[{nombre}]]\n\n"
    return texto[:m.start(1)] + bloque + texto[m.end(1):]


def reciprocos(cfg: Config, b: Boveda) -> list[str]:
    avisos = []
    textos = {n: p.read_text(encoding="utf-8") for n, p in b.conceptos.items()}
    añadir: dict[str, list[str]] = defaultdict(list)
    for a, t in textos.items():
        for r in _relacionados(t):
            real = _existe(b, r)
            if real in textos and real != a and a not in _relacionados(textos[real]) and a not in añadir[real]:
                añadir[real].append(a)
    for destino, nuevos in añadir.items():
        nota = notas.leer(b.conceptos[destino])
        texto = nota.texto
        for n in nuevos:
            texto = _añadir_relacionado(texto, n)
        try:
            notas.escribir(b.conceptos[destino], texto, nota.mtime)
            avisos.append(f"Relacionados en «{destino}»: + {', '.join(nuevos)}")
        except notas.Pisaria:
            pass
    return avisos


def ideas_por_concepto(b: Boveda) -> dict[str, list[dict[str, Any]]]:
    r: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for i in b.ideas:
        for c in i["conceptos"]:
            real = _existe(b, c)
            if real in b.conceptos:
                r[real].append(i)
    return r


def ramas(cfg: Config, b: Boveda) -> list[str]:
    avisos = []
    for c, ideas in ideas_por_concepto(b).items():
        nota = notas.leer(b.conceptos[c])
        if nota.props.get("rama"):
            continue
        votos = Counter(peticiones.rama_actual(i["rama"]) for i in ideas if i["rama"])
        if not votos:
            continue
        rama = votos.most_common(1)[0][0]
        try:
            notas.escribir(b.conceptos[c], notas.poner_props(nota.texto, {"rama": rama}), nota.mtime)
            avisos.append(f"Rama de «{c}»: {rama} (por sus ideas).")
        except notas.Pisaria:
            pass
    return avisos


def canvas(cfg: Config, b: Boveda) -> list[str]:
    """Borrador de mapa conceptual (JSON Canvas) para los conceptos de más de 5 ideas. Una sola
    vez: si el .canvas ya existe, no se toca (es del lector)."""
    avisos = []
    for c, ideas in ideas_por_concepto(b).items():
        if len(ideas) < CANVAS_DESDE:
            continue
        ruta = cfg.dir_conceptos / f"{c}.canvas"
        if ruta.exists():
            continue
        nodos = [{"id": "c", "type": "file", "file": f"30 Conocimiento/Conceptos/{c}.md",
                  "x": -200, "y": -60, "width": 400, "height": 120, "color": "4"}]
        aristas = []
        radio = 520
        for k, i in enumerate(ideas):
            ang = 2 * math.pi * k / len(ideas)
            nodos.append({"id": f"i{k}", "type": "file", "file": f"30 Conocimiento/Ideas/{i['titulo']}.md",
                          "x": int(radio * math.cos(ang)) - 180, "y": int(radio * math.sin(ang)) - 60,
                          "width": 360, "height": 120})
            aristas.append({"id": f"e{k}", "fromNode": "c", "toNode": f"i{k}", "label": i["fuente"].split(" - ")[-1]})
        notas.escribir(ruta, json.dumps({"nodes": nodos, "edges": aristas}, ensure_ascii=False, indent=1) + "\n", nueva=True)
        nota = notas.leer(b.conceptos[c])
        m = re.search(r"^## Mapa conceptual\s*\n(.*?)(?=^## |\Z)", nota.texto, re.S | re.M)
        if m and "[[" not in m.group(1):
            texto = nota.texto[:m.start(1)] + f"![[{c}.canvas]]\n\n\n" + nota.texto[m.end(1):]
            try:
                notas.escribir(b.conceptos[c], texto, nota.mtime)
            except notas.Pisaria:
                pass
        avisos.append(f"Canvas de «{c}» ({len(ideas)} ideas): borrador para reorganizar.")
    return avisos


def avisos_sueltos(b: Boveda) -> list[str]:
    sin_concepto = [i["titulo"] for i in b.ideas if not i["conceptos"]]
    sin_mapa = []
    for c, p in b.conceptos.items():
        t = p.read_text(encoding="utf-8")
        if not re.search(r"^Mapa:\s*\[\[", t, re.M):
            sin_mapa.append(c)
    r = []
    if sin_concepto:
        r.append(f"Ideas sin concepto: {', '.join(sin_concepto[:10])}" + ("…" if len(sin_concepto) > 10 else ""))
    if sin_mapa:
        r.append(f"Conceptos sin mapa: {', '.join(sin_mapa[:10])}" + ("…" if len(sin_mapa) > 10 else ""))
    return r


# ---------- «Qué dice cada autor» ----------

def huella(ideas: list[dict[str, Any]]) -> str:
    return hashlib.sha256(json.dumps(sorted(i["titulo"] + i["texto"] for i in ideas), ensure_ascii=False)
                          .encode()).hexdigest()[:12]


def que_dice_pendientes(cfg: Config, b: Boveda, estado_m: dict[str, Any]) -> list[dict[str, Any]]:
    """Conceptos con ideas de 2 libros o más cuya sección lleva las marcas del robot (o está
    vacía) y cuyas ideas han cambiado desde la última vez."""
    r = []
    for c, ideas in ideas_por_concepto(b).items():
        if len({i["fuente"] for i in ideas}) < 2:
            continue
        texto = b.conceptos[c].read_text(encoding="utf-8")
        m = re.search(r"^## Qué dice cada autor\s*\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
        if not m:
            continue
        contenido = re.sub(r"<!--(?! api:).*?-->", "", m.group(1), flags=re.S).strip()
        nuestro = MARCA_INICIO in contenido
        if contenido and not nuestro:
            continue  # lo escribió el lector (o Claude en el chat): no se toca
        h = huella(ideas)
        if estado_m.get("que_dice", {}).get(c) == h:
            continue
        r.append({"concepto": c, "ideas": ideas, "huella": h})
    return r


def escribir_que_dice(cfg: Config, concepto: str, posturas: list[dict[str, str]], coinciden: str) -> None:
    ruta = cfg.dir_conceptos / f"{concepto}.md"
    nota = notas.leer(ruta)
    texto = nota.texto
    cuerpo = "\n".join(f"- **[[{p['autor']}]]:** {p['postura'].strip()}" for p in posturas if p.get("autor"))
    if coinciden.strip():
        cuerpo += f"\n- **Coinciden y chocan:** {coinciden.strip()}"
    bloque = f"{MARCA_INICIO}\n{cuerpo}\n{MARCA_FIN}"
    if MARCA_INICIO in texto and MARCA_FIN in texto:
        i, j = texto.index(MARCA_INICIO), texto.index(MARCA_FIN) + len(MARCA_FIN)
        texto = texto[:i] + bloque + texto[j:]
    else:
        m = re.search(r"^## Qué dice cada autor\s*\n(.*?)(?=^## |\Z)", texto, re.S | re.M)
        if not m:
            return
        texto = texto[:m.start(1)] + bloque + "\n\n\n" + texto[m.end(1):]
    notas.escribir(ruta, texto, nota.mtime)


# ---------- peticiones ----------

def criba_params(cfg: Config, nombres: dict[str, dict[str, Any]], b: Boveda) -> dict[str, Any]:
    lineas = []
    for n, d in nombres.items():
        idea = next((i for i in b.ideas if i["titulo"] in d["ideas"]), None)
        contexto = (idea["texto"][:300] if idea else "").replace("\n", " ")
        lineas.append(f"- {n} ({'concepto de la idea' if d['concepto'] else 'enlace en el texto'}): «{contexto}»")
    conceptos = ", ".join(sorted(b.conceptos))
    contenido = (f"## Nombres sin nota\n" + "\n".join(lineas) + f"\n\n## Conceptos que ya existen\n{conceptos}\n\n"
                 f"## Autores que ya existen\n{', '.join(sorted(b.autores))}")
    return {
        "model": cfg.modelo("prueba"), "max_tokens": 4000,
        "system": [{"type": "text", "text": peticiones.prompt(cfg, "criba")}],
        "messages": [{"role": "user", "content": contenido}],
        "thinking": {"type": "disabled"},
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": peticiones.ESQUEMA_CRIBA}},
    }


def secciones_mapas(cfg: Config) -> str:
    partes = []
    for rama, mapa in MAPAS.items():
        ruta = cfg.boveda / "30 Conocimiento" / "Mapas" / f"{mapa}.md"
        if ruta.exists():
            temas = [l[3:].strip() for l in ruta.read_text(encoding="utf-8").splitlines()
                     if l.startswith("## ") and not l.startswith("## Todos") and not l.startswith("## Libros")]
            partes.append(f"- {rama}: " + (" · ".join(temas) if temas else "(sin temas todavía)"))
    return "\n".join(partes)
