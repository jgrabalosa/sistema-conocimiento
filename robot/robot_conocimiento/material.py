"""El material de un capítulo, venga del papel (dictado a Claude) o de Zotero (PDF).

**Dictado de papel.** Lo escribe Claude en el chat cuando el lector dice «capítulo finalizado», en
`99 Sistema/Subrayado bruto/Papel/<Título - Autor>/<AAAA-MM-DD HHMM> - cap <id>.md`, y no se
toca nunca más. Formato:

    ---
    tipo: dictado
    libro: "De la brevedad de la vida - Séneca"
    capitulo: c08              # c08 · intro · p1-c02 · p1-intro
    titulo_capitulo: "Título del capítulo"
    fin_libro: false
    fecha: 2026-11-29
    ---
    > [estrella] Texto del subrayado, limpio y sin recortar. (p. 45)
    > [entero] Pasaje que gusta al lector. (p. 46)
    > [paso 1] Primer paso del argumento.
    *Tu apunte:* lo que comentó a mitad.

    **Dudas del dictado:**
    - «simétrico» → «asimétrico» (confirmado)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import notas

MARCA = re.compile(r"^\[(estrella|duda|no|sí|si|entero|paso \d{1,2})\]\s*", re.I)
PAGINA = re.compile(r"\s*\(p\.\s*([^)]+)\)\s*\.?$")


@dataclass
class Subrayado:
    texto: str
    pagina: str = ""
    marca: str = ""  # estrella · duda · no · sí · entero · paso N · ''
    clave: str = ""  # clave de Zotero (PDF); vacío en papel
    indice: int = -1  # página física (PDF)


@dataclass
class Entrada:
    """Lo que se manda a Opus para un capítulo (o una ampliación)."""
    libro: str  # «Título - Autor» (nombre de la ficha)
    formato: str  # papel · pdf
    cap_id: str  # c07 · p1-c02 · e03 · intro
    cap_titulo: str
    parte: str
    subrayados: list[Subrayado]
    apuntes: list[str] = field(default_factory=list)
    dudas: list[str] = field(default_factory=list)
    texto_capitulo: str = ""
    ampliacion: bool = False
    fin_libro: bool = False
    tecnico: bool = False
    origen: str = ""  # ruta del dictado o clave del PDF
    claves: list[str] = field(default_factory=list)  # anotaciones de Zotero que cubre


def cap_id_normalizado(valor: str) -> str:
    v = str(valor or "").strip().lower().replace(" ", "")
    m = re.fullmatch(r"(?:p(\d+)-?)?(?:c|cap|capitulo)?(\d+)", v)
    if m:
        parte = f"p{int(m.group(1))}-" if m.group(1) else ""
        return f"{parte}c{int(m.group(2)):02d}"
    m = re.fullmatch(r"(?:p(\d+)-?)?(intro|introduccion|introducción|prologo|prólogo)", v)
    if m:
        parte = f"p{int(m.group(1))}-" if m.group(1) else ""
        return f"{parte}intro"
    return re.sub(r"[^a-z0-9-]", "", v) or "c00"


def leer_dictado(ruta: Path) -> Entrada:
    nota = notas.leer(ruta)
    p = nota.props
    subrayados, apuntes, dudas = [], [], []
    en_dudas = False
    for linea in nota.cuerpo.splitlines():
        l = linea.strip()
        if not l:
            continue
        if l.startswith("**Dudas del dictado"):
            en_dudas = True
            resto = l.split(":**", 1)[-1].strip() if ":**" in l else ""
            if resto and resto.lower() not in ("ninguna", "ninguna."):
                dudas.append(resto)
            continue
        if en_dudas and l.startswith("- "):
            dudas.append(l[2:].strip())
            continue
        en_dudas = False
        if l.startswith(">"):
            t = l.lstrip(">").strip()
            marca = ""
            m = MARCA.match(t)
            if m:
                marca = m.group(1).lower()
                marca = "sí" if marca == "si" else marca
                t = t[m.end():]
            pagina = ""
            m = PAGINA.search(t)
            if m:
                pagina = m.group(1).strip()
                t = t[:m.start()].rstrip()
            t = re.sub(r"\s*\^[\w-]+$", "", t).strip()
            if t:
                subrayados.append(Subrayado(t, pagina, marca))
        elif l.startswith("*Tu apunte:*"):
            apuntes.append(l.removeprefix("*Tu apunte:*").strip())
    return Entrada(
        libro=str(p.get("libro", "")).strip(),
        formato="papel",
        cap_id=cap_id_normalizado(p.get("capitulo", "")),
        cap_titulo=str(p.get("titulo_capitulo") or "").strip(),
        parte=str(p.get("parte") or "").strip(),
        subrayados=subrayados,
        apuntes=apuntes,
        dudas=dudas,
        fin_libro=bool(p.get("fin_libro")),
        origen=str(ruta),
    )
