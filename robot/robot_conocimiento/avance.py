"""Por dónde va el lector en cada libro y qué capítulos toca procesar esta noche (sin modelo, 0 $).

Regla: «los libros siempre van hacia delante».

**PDF:**
- el avance es la página más lejana entre la última leída (Zotero) y el último subrayado;
- un capítulo se procesa cuando el avance **pasa su última página**, o cuando pasan
  `dias_cierre` días sin subrayados nuevos en el libro (se cierra el capítulo en el que va);
- un subrayado nuevo en un capítulo **ya escrito en la ficha** es una **ampliación**;
- el libro se da por terminado (mapa del libro) cuando ha leído hasta `fraccion_fin` del
  libro, todo lo subrayado está escrito y pasan `dias_cierre` días sin subrayar.

**Papel:** cada dictado nuevo es un capítulo terminado (o una ampliación, si el capítulo ya
está en la ficha). «Fin del libro» pide el mapa la noche siguiente.

En `estado.json` → `libros[<Título - Autor>]` se guarda solo lo que no está en la bóveda:
las anotaciones ya escritas (`vistas`), los dictados ya escritos y lo que va en un lote.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import libros, material, notas, pdf, zotero
from .config import Config
from .material import Entrada, Subrayado


MAX_FALLOS = 2  # un capítulo cuya respuesta no vale dos veces se aparta (no se paga más)


@dataclass
class Plan:
    entradas: list[Entrada] = field(default_factory=list)
    fichas_nuevas: list[str] = field(default_factory=list)  # libros a los que completar la ficha
    mapas: list[str] = field(default_factory=list)  # libros terminados: mapa del libro
    avisos: list[str] = field(default_factory=list)  # para el registro
    avances: dict[str, tuple[str, Path]] = field(default_factory=dict)  # libro → (página, ficha)


def estado_libro(estado: dict[str, Any], libro: str) -> dict[str, Any]:
    return estado.setdefault("libros", {}).setdefault(libro, {
        "vistas": [], "dictados": [], "en_vuelo": [], "terminado": False, "pide_mapa": False,
        "fallos": {},
    })


def _ficha(cfg: Config, plan: Plan, libro: str, formato: str, tecnico: bool, clave: str,
           simular: bool) -> Path | None:
    ruta = libros.buscar(cfg, libro)
    if ruta:
        return ruta
    if simular:
        plan.avisos.append(f"Crearía la ficha de «{libro}».")
        plan.fichas_nuevas.append(libro)
        return None
    ruta = libros.crear(cfg, libro, formato, tecnico, clave)
    plan.fichas_nuevas.append(libro)
    plan.avisos.append(f"Ficha nueva: «{libro}».")
    return ruta


def planificar_pdf(cfg: Config, estado: dict[str, Any], docs: list[zotero.Documento],
                   ahora: datetime, simular: bool = False) -> Plan:
    plan = Plan()
    conf = cfg.sec("libros")
    dias = timedelta(days=int(conf.get("dias_cierre", 7)))
    sub_tecnicos = cfg.sec("zotero").get("subcoleccion_tecnicos", "Técnicos")
    for doc in docs:
        if not doc.titulo:
            continue
        if not doc.es_pdf:
            if doc.anotaciones:
                plan.avisos.append(f"«{doc.titulo}» no es un PDF ({doc.ruta_pdf.name if doc.ruta_pdf else 'sin fichero'}): "
                                   "solo PDF (guía). No se procesa.")
            continue
        subrayables = [a for a in doc.anotaciones if a.tipo in (zotero.TIPO_SUBRAYADO, zotero.TIPO_NOTA)]
        if not subrayables:
            continue
        el = estado_libro(estado, doc.titulo)
        if el.get("terminado"):
            nuevas = [a for a in subrayables if a.clave not in el["vistas"]]
            if not nuevas:
                continue
        tecnico = sub_tecnicos in doc.coleccion
        ficha = _ficha(cfg, plan, doc.titulo, "pdf", tecnico, doc.clave, simular)
        if not doc.ruta_pdf.exists():
            plan.avisos.append(f"No encuentro el PDF de «{doc.titulo}» en Zotero.")
            continue
        caps, paginas = pdf.capitulos(doc.ruta_pdf)
        if not caps:
            plan.avisos.append(f"El PDF de «{doc.titulo}» no tiene índice: no sé dónde empieza cada "
                               "capítulo. Avisar a Claude.")
            continue
        escritos = libros.ids_en_ficha(ficha.read_text(encoding="utf-8")) if ficha else {}
        avance = max([doc.ultima_pagina or -1] + [a.indice for a in subrayables])
        ultima = max(zotero.fecha_anotacion(a) for a in subrayables)
        inactivo = ahora - ultima >= dias
        etiqueta = next((a.pagina for a in sorted(subrayables, key=lambda a: a.indice, reverse=True)), "")
        if doc.ultima_pagina is not None and doc.ultima_pagina >= avance:
            etiqueta = str(doc.ultima_pagina + 1)
        if ficha:
            plan.avances[doc.titulo] = (etiqueta, ficha)
        texto_cache: dict[str, str] = {}
        pendiente_alguno = False
        for cap in caps:
            del_cap = [a for a in subrayables if cap.contiene(a.indice)]
            nuevas = [a for a in del_cap if a.clave not in el["vistas"]]
            if nuevas and el.get("fallos", {}).get(cap.id, 0) >= MAX_FALLOS:
                plan.avisos.append(f"«{doc.titulo}» {cap.id}: apartado tras {MAX_FALLOS} fallos (ver el registro).")
                continue
            if not nuevas or cap.id in el["en_vuelo"]:
                if nuevas:
                    pendiente_alguno = True
                continue
            ya = cap.id in escritos
            cerrado = avance > cap.fin or inactivo
            if not ya and not cerrado:
                pendiente_alguno = True
                continue
            usar = nuevas if ya else del_cap
            subs = [Subrayado(a.texto, a.pagina, a.marca, a.clave, a.indice)
                    for a in usar if a.tipo == zotero.TIPO_SUBRAYADO and a.texto]
            apuntes = [f"(p. {a.pagina}) {a.apunte}" for a in usar if a.apunte]
            texto = ""
            if not simular:
                texto = pdf.texto_capitulo(doc.ruta_pdf, cap, [a.indice for a in usar],
                                           int(conf.get("max_caracteres_capitulo", 200000)))
            plan.entradas.append(Entrada(
                libro=doc.titulo, formato="pdf", cap_id=cap.id, cap_titulo=cap.titulo,
                parte=cap.parte, subrayados=subs, apuntes=apuntes, texto_capitulo=texto,
                ampliacion=ya, tecnico=tecnico, origen=doc.clave, claves=[a.clave for a in usar]))
        if (not pendiente_alguno and inactivo and not el.get("terminado") and not el["en_vuelo"]
                and avance >= float(conf.get("fraccion_fin", 0.9)) * paginas
                and not any(e.libro == doc.titulo for e in plan.entradas)):
            plan.mapas.append(doc.titulo)
    return plan


def planificar_papel(cfg: Config, estado: dict[str, Any], simular: bool = False) -> Plan:
    plan = Plan()
    raiz = cfg.dir_papel
    if not raiz.exists():
        return plan
    for ruta in sorted(raiz.rglob("*.md")):
        rel = ruta.relative_to(raiz).as_posix()
        try:
            e = material.leer_dictado(ruta)
        except Exception as ex:  # noqa: BLE001
            plan.avisos.append(f"No puedo leer el dictado «{rel}»: {ex}")
            continue
        if not e.libro:
            plan.avisos.append(f"El dictado «{rel}» no dice de qué libro es.")
            continue
        el = estado_libro(estado, e.libro)
        if rel in el["dictados"] or rel in el["en_vuelo"]:
            continue
        if el.get("fallos", {}).get(rel, 0) >= MAX_FALLOS:
            plan.avisos.append(f"Dictado «{rel}»: apartado tras {MAX_FALLOS} fallos (ver el registro).")
            continue
        ficha = libros.buscar(cfg, e.libro)
        tecnico = False
        if ficha:
            tecnico = str(notas.leer(ficha).props.get("rama") or "") == "tecnico"
        ficha = ficha or _ficha(cfg, plan, e.libro, "papel", False, "", simular)
        escritos = libros.ids_en_ficha(ficha.read_text(encoding="utf-8")) if ficha else {}
        e.ampliacion = e.cap_id in escritos
        e.tecnico = tecnico
        e.origen = rel
        plan.entradas.append(e)
    for libro, el in estado.get("libros", {}).items():
        if el.get("pide_mapa") and not el.get("en_vuelo") and not el.get("terminado"):
            plan.mapas.append(libro)
    return plan


def unir(*planes: Plan) -> Plan:
    total = Plan()
    for p in planes:
        total.entradas += p.entradas
        total.fichas_nuevas += [x for x in p.fichas_nuevas if x not in total.fichas_nuevas]
        total.mapas += [x for x in p.mapas if x not in total.mapas]
        total.avisos += p.avisos
        total.avances.update(p.avances)
    return total


def guardar_avances(plan: Plan, ahora_ts: float | None = None) -> list[str]:
    """Pone `avance: <página>` en las fichas (si el lector no las está tocando). Devuelve avisos."""
    avisos = []
    for libro, (pagina, ficha) in plan.avances.items():
        try:
            nota = notas.leer(ficha)
            if str(nota.props.get("avance") or "") == str(pagina):
                continue
            notas.escribir(ficha, notas.poner_props(nota.texto, {"avance": pagina}), nota.mtime,
                           ahora=ahora_ts)
        except notas.Pisaria:
            avisos.append(f"Avance de «{libro}» sin guardar: la ficha cambió hace poco.")
    return avisos


def ahora_utc() -> datetime:
    return datetime.now(timezone.utc)
