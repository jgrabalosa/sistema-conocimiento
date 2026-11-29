"""El repaso espaciado (FSRS) de las ideas y de las tarjetas de estudio.

- **Qué entra:** las ideas en `lista` y las tarjetas de `20 Áreas/Estudio/Tarjetas/`. Una idea `lista`
  que vuelve a `borrador` (el robot la amplió) se **pausa** sin perder su progreso; `nueva` y
  `descartada` no entran (una descartada sale del banco). Mazos: `biblioteca`, `tecnicos` y `estudio/<asignatura>`.
- **Algoritmo:** FSRS (librería `fsrs`), sin pasos de aprendizaje en minutos: el repaso es
  una vez al día por Telegram. Retención 0,90; 0,95 para una asignatura en modo examen.
- **Banco:** `99 Sistema/API/repaso.json` (lo escriben el script y el bot, con el bloqueo).
  En cada idea, la propiedad `repaso_proximo` se actualiza de noche para verla en Obsidian.
- **Preguntas:** de test (4 opciones, preparadas de noche en el lote) o abiertas (la de la
  idea, corregida en el momento con Sonnet). La primera vez de cada idea, test.
"""

from __future__ import annotations

import json
import os
import random
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fsrs import Card, Rating, Scheduler

from . import notas
from .config import Config

NOTAS = {"otra_vez": Rating.Again, "dificil": Rating.Hard, "bien": Rating.Good, "facil": Rating.Easy}
NOMBRE_NOTA = {"otra_vez": "Otra vez", "dificil": "Difícil", "bien": "Bien", "facil": "Fácil"}
ESTADOS_REPASO = ("lista",)
ESTADOS_PAUSA = ("borrador",)  # estuvo en lista: se guarda su progreso
USOS_TEST = 3  # tras 3 usos, la pregunta de test se renueva


def vacio() -> dict[str, Any]:
    return {"version": 1, "items": {}}


def cargar(cfg: Config) -> dict[str, Any]:
    if not cfg.repaso.exists():
        return vacio()
    with open(cfg.repaso, encoding="utf-8") as f:
        datos = json.load(f)
    datos.setdefault("items", {})
    return datos


def guardar(cfg: Config, banco: dict[str, Any]) -> None:
    cfg.repaso.parent.mkdir(parents=True, exist_ok=True)
    tmp = cfg.repaso.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(banco, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, cfg.repaso)


def planificador(retencion: float) -> Scheduler:
    return Scheduler(desired_retention=retencion, learning_steps=(), relearning_steps=(), enable_fuzzing=True)


def _seccion(cuerpo: str, nombre: str) -> str:
    m = re.search(rf"^## {re.escape(nombre)}\s*\n(.*?)(?=^## |\Z)", cuerpo, re.S | re.M)
    return re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip() if m else ""


def _texto_idea(cuerpo: str) -> str:
    i = cuerpo.find("\n## ")
    return re.sub(r"<!--.*?-->", "", cuerpo[:i] if i >= 0 else cuerpo, flags=re.S).strip()


# ---------- sincronizar el banco con la bóveda ----------

def leer_tarjetas_estudio(cfg: Config) -> list[dict[str, Any]]:
    """Las tarjetas de `20 Áreas/Estudio/Tarjetas/<asignatura>.md`. Si el lector borra o edita una, manda él."""
    carpeta = cfg.dir_estudio / "Tarjetas"
    tarjetas = []
    if not carpeta.exists():
        return tarjetas
    for ruta in sorted(carpeta.glob("*.md")):
        asignatura = ruta.stem
        tema = ""
        texto = ruta.read_text(encoding="utf-8")
        for bloque in re.split(r"(?=^## |^<!-- id: )", texto, flags=re.M):
            if bloque.startswith("## "):
                tema = bloque.splitlines()[0][3:].strip()
                continue
            m = re.match(r"<!-- id: ([\w-]+) -->\s*\n\*\*P:\*\*\s*(.+?)\n\*\*R:\*\*\s*(.+?)(?:\n\s*\n|\Z)", bloque, re.S)
            if m:
                tarjetas.append({"id": m.group(1), "asignatura": asignatura, "tema": tema,
                                 "pregunta": m.group(2).strip(), "respuesta": m.group(3).strip()})
    return tarjetas


def sincronizar(cfg: Config, banco: dict[str, Any], hoy: date | None = None) -> dict[str, int]:
    """Añade, actualiza y quita items según la bóveda. Devuelve un recuento."""
    hoy = hoy or date.today()
    items = banco["items"]
    vistos = set()
    altas = cambios = 0
    if cfg.dir_ideas.exists():
        for ruta in cfg.dir_ideas.glob("*.md"):
            nota = notas.leer(ruta)
            estado_ = str(nota.props.get("estado") or "")
            iid = f"idea:{ruta.stem}"
            if estado_ in ESTADOS_PAUSA and iid in items:
                items[iid]["pausada"] = True
                vistos.add(iid)
                continue
            if estado_ not in ESTADOS_REPASO:
                continue
            pregunta = _seccion(nota.cuerpo, "Pregunta")
            respuesta = _seccion(nota.cuerpo, "Respuesta")
            if not pregunta or not respuesta:
                continue
            vistos.add(iid)
            datos = {"tipo": "idea", "pausada": False, "mazo": "tecnicos" if nota.props.get("rama") == "tecnico" else "biblioteca",
                     "titulo": ruta.stem, "texto": _texto_idea(nota.cuerpo), "pregunta": pregunta,
                     "respuesta": respuesta}
            altas, cambios = _upsert(items, iid, datos, hoy, altas, cambios)
    for t in leer_tarjetas_estudio(cfg):
        iid = f"estudio:{t['id']}"
        vistos.add(iid)
        datos = {"tipo": "tarjeta", "mazo": f"estudio/{t['asignatura']}", "titulo": t["tema"],
                 "texto": f"{t['tema']}: {t['respuesta']}", "pregunta": t["pregunta"], "respuesta": t["respuesta"]}
        altas, cambios = _upsert(items, iid, datos, hoy, altas, cambios)
    bajas = [k for k in items if k not in vistos]
    for k in bajas:
        del items[k]
    return {"altas": altas, "cambios": cambios, "bajas": len(bajas), "total": len(items)}


def _upsert(items, iid, datos, hoy, altas, cambios):
    it = items.get(iid)
    if it is None:
        items[iid] = {**datos, "test": None, "test_usos": 0, "card": Card().to_dict(),
                      "alta": hoy.isoformat(), "repasos": 0, "historial": []}
        return altas + 1, cambios
    if it["pregunta"] != datos["pregunta"] or it["respuesta"] != datos["respuesta"]:
        it["test"] = None
        cambios += 1
    it.update(datos)
    return altas, cambios


def sin_test(banco: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": k, **v} for k, v in banco["items"].items()
            if not v.get("pausada") and (not v.get("test") or v.get("test_usos", 0) >= USOS_TEST)]


def poner_tests(banco: dict[str, Any], preguntas: list[dict[str, Any]]) -> int:
    n = 0
    for p in preguntas:
        it = banco["items"].get(p.get("id"))
        ops = p.get("opciones") or []
        if not it or len(ops) != 4 or not 0 <= int(p.get("correcta", -1)) <= 3:
            continue
        it["test"] = {"pregunta": p["pregunta"], "opciones": ops, "correcta": int(p["correcta"]),
                      "explicacion": p.get("explicacion", "")}
        it["test_usos"] = 0
        n += 1
    return n


def proximos(banco: dict[str, Any]) -> dict[str, str]:
    """{título de idea: fecha del próximo repaso} para escribirlo en las notas."""
    r = {}
    for k, v in banco["items"].items():
        if v["tipo"] == "idea":
            due = v["card"].get("due")
            r[v["titulo"]] = due[:10] if due else ""
    return r


def escribir_proximos(cfg: Config, banco: dict[str, Any]) -> int:
    n = 0
    for titulo, fecha in proximos(banco).items():
        ruta = cfg.dir_ideas / f"{titulo}.md"
        if not ruta.exists():
            continue
        nota = notas.leer(ruta)
        if str(nota.props.get("repaso_proximo") or "") == fecha:
            continue
        try:
            notas.escribir(ruta, notas.poner_props(nota.texto, {"repaso_proximo": fecha}), nota.mtime)
            n += 1
        except notas.Pisaria:
            pass
    return n


# ---------- la sesión ----------

def _vence(it: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(it["card"]["due"])


def elegir(banco: dict[str, Any], n: int, ahora: datetime | None = None, mazo: str | None = None,
           examenes: dict[str, str] | None = None, semilla: int | None = None) -> list[str]:
    """Hasta `n` items: primero las asignaturas en modo examen, luego los que vencen (los más
    atrasados antes) y, si sobra sitio, nuevos. Mezclados, para no adivinar el tema."""
    ahora = ahora or datetime.now(timezone.utc)
    rnd = random.Random(semilla)
    items = {k: v for k, v in banco["items"].items()
             if (mazo is None or v["mazo"] == mazo or v["mazo"].startswith(mazo + "/"))
             and (v.get("test") or v.get("repasos", 0) > 0) and not v.get("pausada")}
    examen = {f"estudio/{a}" for a, f in (examenes or {}).items() if f >= ahora.date().isoformat()}
    vencen = [k for k, v in items.items() if v.get("repasos", 0) > 0 and _vence(v) <= ahora]
    vencen.sort(key=lambda k: (items[k]["mazo"] not in examen, _vence(items[k])))
    nuevos = [k for k, v in items.items() if v.get("repasos", 0) == 0]
    nuevos.sort(key=lambda k: (items[k]["mazo"] not in examen, items[k].get("alta", "")))
    elegidos = vencen[:n]
    if len(elegidos) < n:
        elegidos += nuevos[: n - len(elegidos)]
    rnd.shuffle(elegidos)
    return elegidos


def modo(it: dict[str, Any], rnd: random.Random | None = None) -> str:
    """test · abierta · feynman.

    La primera vez, test. Después, abiertas 4 de cada 10; cuando la idea ya se sabe
    (estabilidad de 7 días o más), 7 de cada 10: recordar sin opciones enseña más cuando ya
    se recuerda (Smith y Karpicke, 2014). En las ideas de libros, 1 de cada 4 abiertas es tipo
    Feynman («explícaselo a alguien de 10 años»)."""
    rnd = rnd or random.Random()
    if not it.get("test"):
        abierta = True
    elif it.get("repasos", 0) == 0:
        return "test"
    else:
        estabilidad = (it.get("card") or {}).get("stability") or 0
        abierta = rnd.random() < (0.7 if estabilidad >= 7 else 0.4)
    if not abierta:
        return "test"
    if it.get("tipo") == "idea" and it.get("repasos", 0) > 0 and rnd.random() < 0.25:
        return "feynman"
    return "abierta"


def opciones_barajadas(it: dict[str, Any], rnd: random.Random | None = None) -> tuple[list[str], int]:
    rnd = rnd or random.Random()
    ops = list(enumerate(it["test"]["opciones"]))
    rnd.shuffle(ops)
    orden = [o for _, o in ops]
    correcta = next(i for i, (k, _) in enumerate(ops) if k == it["test"]["correcta"])
    return orden, correcta


def repasar(banco: dict[str, Any], iid: str, nota: str, modo_: str, retencion: float,
            ahora: datetime | None = None) -> datetime:
    """Apunta la respuesta y devuelve cuándo vuelve a tocar."""
    ahora = ahora or datetime.now(timezone.utc)
    it = banco["items"][iid]
    card = Card.from_dict(it["card"])
    card, _ = planificador(retencion).review_card(card, NOTAS[nota], ahora)
    it["card"] = card.to_dict()
    it["repasos"] = it.get("repasos", 0) + 1
    if modo_ == "test":
        it["test_usos"] = it.get("test_usos", 0) + 1
    it["historial"] = (it.get("historial", []) + [{"fecha": ahora.isoformat(timespec="minutes"),
                                                   "modo": modo_, "nota": nota}])[-20:]
    return card.due


def retencion_de(cfg: Config, it: dict[str, Any], examenes: dict[str, str], hoy: date | None = None) -> float:
    conf = cfg.sec("repaso")
    hoy = hoy or date.today()
    if it["mazo"].startswith("estudio/") and examenes.get(it["mazo"][4:], "") >= hoy.isoformat():
        return float(conf.get("retencion_examen", 0.95))
    return float(conf.get("retencion", 0.90))
