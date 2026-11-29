"""Los capítulos de un PDF, a partir de su índice (PyMuPDF), y su texto.

Los índices de los libros son muy distintos:
- un ensayo: 16 entradas de nivel 1, sin numerar;
- muchos libros técnicos: capítulos numerados («1. …») en el nivel 1;
- otros: «PARTE I» en el nivel 2 y los capítulos numerados en el nivel 3.

Regla: el **nivel de los capítulos** es el que tiene más entradas numeradas (si no hay
ninguna numerada, el nivel 1). Una entrada de un nivel superior que tiene capítulos
numerados debajo es una **parte**. Cualquier otra entrada de ese nivel o de uno superior que
no esté dentro de un capítulo es un capítulo (introducciones, prólogos, notas…): si no tiene
subrayados, simplemente no se procesa.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

NUMERADO = re.compile(r"^\s*(cap[ií]tulo\s+)?(\d{1,3}|[IVXLC]{1,6})[\.\s:—-]", re.I)
PARTE = re.compile(r"^\s*parte\b", re.I)


@dataclass
class Capitulo:
    id: str  # «c07», «p1-c02», «intro»… (lo usan los ids de bloque)
    titulo: str
    parte: str  # título de la parte, o ""
    inicio: int  # página física, desde 0
    fin: int  # última página física, incluida

    def contiene(self, indice: int) -> bool:
        return self.inicio <= indice <= self.fin


def nivel_capitulos(toc: list[list]) -> int:
    numerados = Counter(nivel for nivel, titulo, _ in toc if NUMERADO.match(titulo) and not PARTE.match(titulo))
    if not numerados:
        return 1
    return max(numerados.items(), key=lambda kv: (kv[1], -kv[0]))[0]


def capitulos_de_indice(toc: list[list], paginas: int) -> list[Capitulo]:
    """Convierte el índice ([nivel, título, página desde 1]) en capítulos."""
    toc = [t for t in toc if len(t) >= 3 and 1 <= t[2] <= paginas]
    if not toc:
        return []
    L = nivel_capitulos(toc)
    n = len(toc)
    # ¿Tiene capítulos numerados debajo? → parte
    es_parte = [False] * n
    for i, (nivel, titulo, _) in enumerate(toc):
        if nivel >= L:
            continue
        j = i + 1
        while j < n and toc[j][0] > nivel:
            if toc[j][0] == L and NUMERADO.match(toc[j][1]):
                es_parte[i] = True
                break
            j += 1
        if PARTE.match(titulo) and L > nivel:
            es_parte[i] = es_parte[i] or any(toc[k][0] == L for k in range(i + 1, j))
    # Un «envoltorio» (el título del libro que lo contiene todo, o algo que contiene partes)
    # no es ni parte ni capítulo: se salta.
    def subarbol(i: int) -> range:
        j = i + 1
        while j < n and toc[j][0] > toc[i][0]:
            j += 1
        return range(i + 1, j)

    envoltorio = [False] * n
    for i in range(n):
        if not es_parte[i]:
            continue
        sub = subarbol(i)
        unico_arriba = toc[i][0] == min(t[0] for t in toc) and len(sub) == n - 1 - i and \
            sum(1 for t in toc if t[0] == toc[i][0]) == 1
        if any(es_parte[j] for j in sub) or unico_arriba:
            es_parte[i] = False
            envoltorio[i] = True
    marcas: list[tuple[int, str, str]] = []  # (índice en toc, tipo, parte)
    parte_actual, nivel_parte, dentro_cap = "", 0, None
    for i, (nivel, titulo, _) in enumerate(toc):
        if dentro_cap is not None and nivel > dentro_cap:
            continue
        dentro_cap = None
        if envoltorio[i]:
            continue
        if parte_actual and nivel <= nivel_parte:
            parte_actual = ""
        if es_parte[i]:
            parte_actual, nivel_parte = titulo.strip(), nivel
            marcas.append((i, "parte", parte_actual))
            continue
        if nivel <= L:
            marcas.append((i, "capitulo", parte_actual))
            dentro_cap = nivel
    capitulos: list[Capitulo] = []
    num_parte, num_cap = 0, 0
    partes_vistas: dict[str, int] = {}
    for k, (i, tipo, parte) in enumerate(marcas):
        inicio = toc[i][2] - 1
        fin = (toc[marcas[k + 1][0]][2] - 2) if k + 1 < len(marcas) else paginas - 1
        fin = max(fin, inicio)
        if tipo == "parte":
            num_parte += 1
            partes_vistas[parte] = num_parte
            num_cap = 0
            continue
        titulo = toc[i][1].strip()
        m = NUMERADO.match(titulo)
        if m and m.group(2).isdigit():
            num = int(m.group(2))
        else:
            num_cap += 1
            num = None
        if num is not None:
            num_cap = num
        prefijo = f"p{partes_vistas[parte]}-" if parte else ""
        cid = f"{prefijo}c{num:02d}" if num is not None else f"{prefijo}e{len(capitulos) + 1:02d}"
        capitulos.append(Capitulo(cid, titulo, parte, inicio, fin))
    return capitulos


def capitulos(ruta: Path) -> tuple[list[Capitulo], int]:
    import pymupdf

    with pymupdf.open(ruta) as doc:
        return capitulos_de_indice(doc.get_toc(simple=True), doc.page_count), doc.page_count


def texto_capitulo(ruta: Path, cap: Capitulo, indices_subrayados: list[int], max_caracteres: int) -> str:
    """El texto del capítulo, página a página. Si es muy largo, solo las páginas con
    subrayados y sus vecinas (nunca el PDF entero: cada página entraría también como imagen)."""
    import pymupdf

    with pymupdf.open(ruta) as doc:
        def pagina(i: int) -> str:
            p = doc[i]
            etiqueta = p.get_label() or str(i + 1)
            return f"[p. {etiqueta}]\n{p.get_text().strip()}\n"

        todas = list(range(cap.inicio, min(cap.fin, doc.page_count - 1) + 1))
        texto = "".join(pagina(i) for i in todas)
        if len(texto) <= max_caracteres:
            return texto
        elegidas = sorted({j for i in indices_subrayados for j in (i - 1, i, i + 1) if j in todas})
        texto = "[Capítulo largo: solo las páginas con subrayados y sus vecinas]\n" + "".join(
            pagina(i) for i in elegidas)
        return texto[:max_caracteres]
