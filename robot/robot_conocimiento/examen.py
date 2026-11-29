"""El examen semanal por tema.

- **Miércoles** (con el aviso de las 8:00): el robot elige un tema por código, gratis. Es un
  concepto con al menos 2 ideas en `lista` (mejor de varios libros), rotando por ramas:
  las de la app y «otros» (ver `peticiones.RAMAS`). **Ni técnicos ni estudio. Solo ideas `lista`.**
  Manda qué repasar: el concepto, las ideas y los capítulos de donde salen.
- **Viernes por la noche** (o la primera pasada desde el viernes): Sonnet prepara el examen
  en el lote: 5 de test + 2 abiertas (una de relacionar autores y una Feynman).
- **Sábado a las 12:00** (o en cuanto esté listo y el PC encendido): el examen por Telegram.
  Las respuestas cuentan también para el repaso espaciado.

Todo vive en `datos/examen.json` (fuera de la bóveda), con el bloqueo de escritura.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from . import notas, peticiones
from .config import Config

RAMAS_EXAMEN = peticiones.RAMAS_APP + ["otros"]
NOMBRE_RAMA = {r: n.lower() if r != "cuerpo-salud" else "cuerpo y salud" for r, n in peticiones.NOMBRE_RAMA.items()}
SEMANAS_SIN_REPETIR = 6


def ruta(cfg: Config):
    return cfg.dir_datos / "examen.json"


def cargar(cfg: Config) -> dict[str, Any]:
    if ruta(cfg).exists():
        return json.loads(ruta(cfg).read_text(encoding="utf-8"))
    return {"rotacion": 0, "usados": [], "actual": None, "historial": []}


def guardar(cfg: Config, datos: dict[str, Any]) -> None:
    from .estado import guardar as guardar_json

    ruta(cfg).parent.mkdir(parents=True, exist_ok=True)
    guardar_json(ruta(cfg), datos)


def ideas_lista(cfg: Config) -> list[dict[str, Any]]:
    """Las ideas en `lista` con lo necesario para el examen."""
    r = []
    if not cfg.dir_ideas.exists():
        return r
    for p in sorted(cfg.dir_ideas.glob("*.md")):
        n = notas.leer(p)
        if str(n.props.get("estado") or "") != "lista":
            continue
        caps = []
        for s in n.props.get("subrayados") or []:
            m = re.match(r"\[\[(.+?)#\^((?:p\d+-)?(?:c\d+|e\d+|intro))-s\d+", str(s))
            if m and (m.group(1), m.group(2)) not in caps:
                caps.append((m.group(1), m.group(2)))
        cuerpo = n.cuerpo
        i = cuerpo.find("\n## ")
        r.append({
            "titulo": p.stem,
            "rama": peticiones.rama_actual(str(n.props.get("rama") or "")),
            "conceptos": [notas.quitar_enlace(c) for c in (n.props.get("conceptos") or []) if notas.quitar_enlace(c)],
            "fuente": notas.quitar_enlace(n.props.get("fuente")),
            "texto": re.sub(r"<!--.*?-->", "", cuerpo[:i] if i >= 0 else cuerpo, flags=re.S).strip(),
            "capitulos": caps,
        })
    return r


def elegir_tema(cfg: Config, datos: dict[str, Any]) -> dict[str, Any] | None:
    """El concepto con más ideas `lista` (y de más libros) de la rama que toca; si una rama no
    tiene, la siguiente. No repite un concepto en `SEMANAS_SIN_REPETIR` semanas."""
    ideas = [i for i in ideas_lista(cfg) if i["rama"] in RAMAS_EXAMEN]
    usados = datos.get("usados", [])[-SEMANAS_SIN_REPETIR:]
    inicio = datos.get("rotacion", 0)
    for k in range(len(RAMAS_EXAMEN)):
        rama = RAMAS_EXAMEN[(inicio + k) % len(RAMAS_EXAMEN)]
        por_concepto: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for i in ideas:
            if i["rama"] == rama:
                for c in i["conceptos"]:
                    por_concepto[c].append(i)
        candidatos = [(c, v) for c, v in por_concepto.items() if len(v) >= 2 and c not in usados]
        if not candidatos:
            continue
        concepto, lista_ = max(candidatos, key=lambda cv: (len({i["fuente"] for i in cv[1]}), len(cv[1]), cv[0]))
        datos["rotacion"] = (inicio + k + 1) % len(RAMAS_EXAMEN)
        return {"tema": concepto, "rama": rama, "ideas": [i["titulo"] for i in lista_][:8]}
    return None


def anunciar(cfg: Config, datos: dict[str, Any], hoy: date) -> str | None:
    """Elige el tema y devuelve el mensaje del miércoles (o None si no hay ideas suficientes)."""
    tema = elegir_tema(cfg, datos)
    sabado = hoy + timedelta(days=(5 - hoy.weekday()) % 7)
    if not tema:
        datos["actual"] = None
        return ("📚 Esta semana no hay examen: hacen falta al menos 2 ideas en «lista» sobre un mismo concepto "
                "(de cualquier rama menos los técnicos).")
    datos["actual"] = {**tema, "anunciado": hoy.isoformat(), "fecha": sabado.isoformat(), "preguntas": None,
                       "pedido": False, "hecho": False, "avisado_sin_preguntas": False}
    datos.setdefault("usados", []).append(tema["tema"])
    ideas = {i["titulo"]: i for i in ideas_lista(cfg)}
    caps = []
    for t in tema["ideas"]:
        for c in ideas.get(t, {}).get("capitulos", []):
            if c not in caps:
                caps.append(c)
    return (f"📚 Examen del sábado a las 12:00: «{tema['tema']}» ({NOMBRE_RAMA[tema['rama']]}).\n\n"
            "Ideas que entran:\n" + "\n".join(f"• {t}" for t in tema["ideas"]) +
            ("\n\nDónde están en los libros:\n" + "\n".join(f"• {lib}, {cap}" for lib, cap in caps) if caps else "") +
            f"\n\nY el concepto «{tema['tema']}» en Obsidian.\n"
            "Consejo: antes de releer, intenta escribir o decir lo que recuerdas; después, relee.")


def toca_preparar(datos: dict[str, Any], hoy: date) -> bool:
    a = datos.get("actual")
    if not a or a.get("preguntas") or a.get("pedido") or a.get("hecho"):
        return False
    return hoy >= date.fromisoformat(a["fecha"]) - timedelta(days=1)


def peticion(cfg: Config, n: int, datos: dict[str, Any]) -> peticiones.Peticion:
    a = datos["actual"]
    ideas = {i["titulo"]: i for i in ideas_lista(cfg)}
    partes = [f"Tema: {a['tema']} (rama {a['rama']})", "", "## Ideas"]
    for t in a["ideas"]:
        i = ideas.get(t)
        if i:
            partes.append(f"### {t}\nLibro: {i['fuente']}\n{i['texto']}")
    concepto = cfg.dir_conceptos / f"{a['tema']}.md"
    if concepto.exists():
        partes += ["", "## La nota del concepto", concepto.read_text(encoding="utf-8")[:6000]]
    return peticiones.examen(cfg, n, "\n".join(partes), a["tema"])


def poner_preguntas(datos: dict[str, Any], r: dict[str, Any], titulos: list[str]) -> int:
    """Guarda el examen que vuelve del lote (descarta preguntas mal formadas)."""
    test = [q for q in r.get("test", []) if len(q.get("opciones", [])) == 4 and 0 <= int(q.get("correcta", -1)) <= 3]
    abiertas = [q for q in r.get("abiertas", []) if q.get("pregunta")]
    for q in test + abiertas:
        q["ideas"] = [t for t in (q.get("ideas") or ([q["idea"]] if q.get("idea") else [])) if t in titulos]
    datos["actual"]["preguntas"] = {"test": test[:5], "abiertas": abiertas[:2]}
    return len(test[:5]) + len(abiertas[:2])


def toca_examen(datos: dict[str, Any], ahora: datetime, hora: str = "12:00") -> bool:
    a = datos.get("actual")
    if not a or not a.get("preguntas") or a.get("hecho") or a.get("en_curso"):
        return False
    hh, mm = (int(x) for x in hora.split(":"))
    fecha = date.fromisoformat(a["fecha"])
    return ahora.date() > fecha or (ahora.date() == fecha and (ahora.hour, ahora.minute) >= (hh, mm))
