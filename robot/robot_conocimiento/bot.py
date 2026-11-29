"""El bot de Telegram: tarea «Conocimiento Telegram» (al iniciar sesión, se reinicia si se cae).

- Solo atiende al chat del lector.
- **Por la mañana** (`[aviso] hora`, o al encender el PC si estaba apagado): lo que hizo el
  robot por la noche (capítulos, ideas, huecos del feedback, tarjetas, avisos).
- **Repaso** (`[repaso] hora`): hasta N preguntas, una a una. Test con botones (se corrige sin
  modelo) o abierta (la corrige Sonnet en el momento; si la API falla, el lector se pone la nota).
- Órdenes: /repaso [biblioteca|tecnicos|estudio|<asignatura>], /saltar, /parar, /examen <asignatura>
  <AAAA-MM-DD>, /examenes, /resumen <asignatura>, /pausa, /seguir, /estado, /ayuda.

Lo que recuerda el bot (sesión de repaso, exámenes, pedidos) va en `datos/bot.json`, fuera
de la bóveda. El banco de preguntas lo comparte con el script, siempre con el bloqueo.
"""

from __future__ import annotations

import json
import random
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from typing import Any

from . import api, consumos, estado as est, examen, notas, peticiones, repaso
from .bloqueo import Bloqueo, Ocupado
from .config import Config
from .noche import resumen
from .telegram import Telegram

AYUDA = ("Robot de conocimiento. Órdenes:\n"
         "/repaso — una tanda de repaso (también /repaso tecnicos, /repaso estudio o /repaso <asignatura>)\n"
         "/saltar — pasar la pregunta actual · /parar — terminar el repaso\n"
         "/examen — el examen semanal · /examen <asignatura> <AAAA-MM-DD> — modo examen de estudio\n"
         "/examenes — ver los exámenes · /resumen <asignatura> — resumen de estudio esta noche\n"
         "/pausa · /seguir — parar o reanudar el robot\n"
         "/estado — cómo está el robot")
LETRAS = "ABCD"


# ---------- lo que recuerda el bot ----------

def _cargar(cfg: Config) -> dict[str, Any]:
    if cfg.estado_bot.exists():
        try:
            return json.loads(cfg.estado_bot.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"sesion": None, "ultimo_aviso": None, "ultimo_repaso": None, "examenes": {}, "pedidos": []}


def _guardar(cfg: Config, datos: dict[str, Any]) -> None:
    est.guardar(cfg.estado_bot, datos)


def _leer_offset(cfg: Config) -> int | None:
    try:
        return int(cfg.offset_bot.read_text().strip())
    except (FileNotFoundError, ValueError):
        return None


def _guardar_offset(cfg: Config, offset: int) -> None:
    cfg.offset_bot.parent.mkdir(parents=True, exist_ok=True)
    cfg.offset_bot.write_text(str(offset))


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().casefold().strip()


def _asignaturas(cfg: Config) -> list[str]:
    carpeta = cfg.dir_estudio / "Tarjetas"
    nombres = {p.stem for p in carpeta.glob("*.md")} if carpeta.exists() else set()
    banco = repaso.cargar(cfg)
    nombres |= {v["mazo"][4:] for v in banco["items"].values() if v["mazo"].startswith("estudio/")}
    return sorted(nombres)


def _buscar_asignatura(cfg: Config, texto: str, extra: list[str] | None = None) -> str | None:
    t = _norm(texto)
    if not t:
        return None
    candidatas = sorted(set(_asignaturas(cfg)) | set(extra or []))
    exactas = [a for a in candidatas if _norm(a) == t]
    if exactas:
        return exactas[0]
    parecidas = [a for a in candidatas if t in _norm(a)]
    return parecidas[0] if len(parecidas) == 1 else None


# ---------- el repaso ----------

class Repaso:
    def __init__(self, cfg: Config, tg: Telegram, datos: dict[str, Any], cli=None, rnd: random.Random | None = None,
                 ahora: datetime | None = None):
        self.cfg, self.tg, self.datos, self.cli = cfg, tg, datos, cli
        self.rnd = rnd or random.Random()
        self.ahora = ahora

    def _ahora(self) -> datetime:
        return self.ahora or datetime.now(timezone.utc)

    def empezar(self, mazo: str | None = None, automatico: bool = False) -> None:
        n = int(self.cfg.sec("repaso").get("preguntas", 6))
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            banco = repaso.cargar(self.cfg)
        ids = repaso.elegir(banco, n, self._ahora(), mazo, self.datos.get("examenes"),
                            semilla=self.rnd.randrange(10 ** 9))
        if not ids:
            if not automatico:
                self.tg.enviar("No hay nada que repasar ahora mismo. 🎉" if banco["items"] else
                               "Aún no hay preguntas: entran las ideas que pases a «lista» y las tarjetas de estudio.")
            self.datos["sesion"] = None
            return
        self.datos["sesion"] = {"cola": ids, "total": len(ids), "hechas": 0, "bien": 0, "actual": None}
        self.tg.enviar(("🧠 Repaso de hoy" if automatico else "🧠 Repaso") + f": {len(ids)} preguntas. "
                       "Contesta cuando puedas.")
        self.siguiente()

    def siguiente(self) -> None:
        s = self.datos.get("sesion")
        if not s:
            return
        if not s["cola"]:
            self.tg.enviar(f"✅ Repaso hecho: {s['bien']} de {s['hechas']} bien.")
            self.datos["sesion"] = None
            return
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            banco = repaso.cargar(self.cfg)
        iid = s["cola"].pop(0)
        it = banco["items"].get(iid)
        if not it:
            return self.siguiente()
        num = s["hechas"] + 1
        m = repaso.modo(it, self.rnd)
        if m == "test":
            opciones, correcta = repaso.opciones_barajadas(it, self.rnd)
            texto = f"Pregunta {num}/{s['total']}\n\n{it['test']['pregunta']}\n\n" + "\n".join(
                f"{LETRAS[i]}) {o}" for i, o in enumerate(opciones))
            msg = self.tg.enviar(texto, [[(LETRAS[i], f"r:{LETRAS[i]}") for i in range(len(opciones))]])
            s["actual"] = {"id": iid, "modo": "test", "correcta": correcta, "opciones": opciones,
                           "mensaje": (msg or {}).get("message_id")}
        elif m == "feynman":
            self.tg.enviar(f"Pregunta {num}/{s['total']} · explícaselo a alguien de 10 años\n\n{it['pregunta']}")
            s["actual"] = {"id": iid, "modo": "feynman"}
        else:
            self.tg.enviar(f"Pregunta {num}/{s['total']} · contesta con tus palabras\n\n{it['pregunta']}")
            s["actual"] = {"id": iid, "modo": "abierta"}

    def _apuntar(self, iid: str, nota: str, modo_: str) -> datetime | None:
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            banco = repaso.cargar(self.cfg)
            it = banco["items"].get(iid)
            if not it:
                return None
            ret = repaso.retencion_de(self.cfg, it, self.datos.get("examenes", {}))
            vuelve = repaso.repasar(banco, iid, nota, modo_, ret, self._ahora())
            repaso.guardar(self.cfg, banco)
        s = self.datos["sesion"]
        s["hechas"] += 1
        if nota in ("bien", "facil"):
            s["bien"] += 1
        s["actual"] = None
        return vuelve

    def boton(self, dato: str) -> str:
        """Respuesta a un botón. Devuelve el texto corto para el aviso del botón."""
        s = self.datos.get("sesion")
        actual = (s or {}).get("actual")
        if not actual:
            return "Esa pregunta ya no está activa."
        if dato.startswith("r:") and actual["modo"] == "test":
            elegida = LETRAS.index(dato[2:3])
            bien = elegida == actual["correcta"]
            with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
                it = repaso.cargar(self.cfg)["items"].get(actual["id"], {})
            if actual.get("mensaje"):
                self.tg.quitar_botones(actual["mensaje"])
            explicacion = (it.get("test") or {}).get("explicacion", "")
            correcta = f"{LETRAS[actual['correcta']]}) {actual['opciones'][actual['correcta']]}"
            self.tg.enviar(("✅ Bien. " if bien else f"❌ Era la {correcta}. ") + explicacion)
            self._apuntar(actual["id"], "bien" if bien else "otra_vez", "test")
            self.siguiente()
            return "Bien" if bien else "No"
        if dato.startswith("n:") and actual["modo"] == "autonota":
            nota = dato[2:]
            if actual.get("mensaje"):
                self.tg.quitar_botones(actual["mensaje"])
            vuelve = self._apuntar(actual["id"], nota, "abierta")
            self.tg.enviar(f"Apuntado: {repaso.NOMBRE_NOTA[nota]}." + (f" Vuelve el {vuelve:%d-%m}." if vuelve else ""))
            self.siguiente()
            return repaso.NOMBRE_NOTA[nota]
        return "Esa pregunta ya no está activa."

    def respuesta(self, texto: str) -> bool:
        """Una respuesta escrita. True si era para el repaso."""
        s = self.datos.get("sesion")
        actual = (s or {}).get("actual")
        if not actual or actual["modo"] not in ("abierta", "feynman"):
            return False
        feynman = actual["modo"] == "feynman"
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            it = repaso.cargar(self.cfg)["items"].get(actual["id"])
        if not it:
            s["actual"] = None
            self.siguiente()
            return True
        try:
            cli = self.cli or api.cliente()
            params = peticiones.corregir(self.cfg, it, texto, "FEYNMAN" if feynman else "")
            msg = cli.messages.create(**params)
            consumos.apuntar(self.cfg, trabajo="corregir", modelo=params["model"],
                             uso=consumos.uso_de_respuesta(msg.usage), lote=False, id_peticion=getattr(msg, "id", ""))
            r = peticiones.json_de_respuesta(msg)
            nota = r["nota"] if r.get("nota") in repaso.NOTAS else "dificil"
            vuelve = self._apuntar(actual["id"], nota, "feynman" if feynman else "abierta")
            self.tg.enviar(f"{repaso.NOMBRE_NOTA[nota]}. {r.get('comentario', '')}\n\n"
                           f"Respuesta: {it['respuesta']}" + (f"\n(Vuelve el {vuelve:%d-%m}.)" if vuelve else ""))
            self.siguiente()
        except Exception as e:  # noqa: BLE001 - sin API: el lector se pone la nota
            msg = self.tg.enviar(f"No puedo corregirla ahora ({type(e).__name__}). La respuesta era:\n\n"
                                 f"{it['respuesta']}\n\n¿Qué tal te ha ido?",
                                 [[(repaso.NOMBRE_NOTA[k], f"n:{k}") for k in ("otra_vez", "dificil", "bien", "facil")]])
            s["actual"] = {"id": actual["id"], "modo": "autonota", "mensaje": (msg or {}).get("message_id")}
        return True

    def saltar(self) -> None:
        s = self.datos.get("sesion")
        if not s:
            self.tg.enviar("No hay ningún repaso en marcha.")
            return
        actual = s.get("actual") or {}
        if actual.get("mensaje"):
            self.tg.quitar_botones(actual["mensaje"])
        s["actual"] = None
        self.siguiente()


# ---------- la pregunta de generación de la mañana ----------

GENERACIONES_AL_DIA = 2
DIAS_MAX_GENERACION = 10


class Generacion:
    """«*Libro*, cap. N: ¿cuál es la idea en una frase?». El lector contesta, Sonnet lo compara con
    la idea del capítulo del robot, y su frase se guarda en la ficha («*Tu idea:*»)."""

    def __init__(self, cfg: Config, tg: Telegram, datos: dict[str, Any], cli=None, hoy: date | None = None):
        self.cfg, self.tg, self.datos, self.cli = cfg, tg, datos, cli
        self.hoy = hoy or date.today()

    def preguntar(self) -> bool:
        """Manda la siguiente pregunta pendiente (como mucho GENERACIONES_AL_DIA al día)."""
        if self.datos.get("generacion_actual"):
            return False
        if self.datos.get("generaciones_fecha") != self.hoy.isoformat():
            self.datos["generaciones_fecha"] = self.hoy.isoformat()
            self.datos["generaciones_hoy"] = 0
        if self.datos.get("generaciones_hoy", 0) >= GENERACIONES_AL_DIA:
            return False
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            cola = est.leer_cola(self.cfg, "generacion")
            limite = (self.hoy - timedelta(days=DIAS_MAX_GENERACION)).isoformat()
            cola = [g for g in cola if g.get("fecha", "") >= limite]
            g = cola.pop(0) if cola else None
            est.poner_cola(self.cfg, "generacion", cola)
        if not g:
            return False
        self.datos["generacion_actual"] = g
        self.datos["generaciones_hoy"] = self.datos.get("generaciones_hoy", 0) + 1
        self.tg.enviar(f"✍️ Antes de mirar la ficha: {g['libro']} — {g['cap_titulo']}.\n"
                       "¿Cuál es la idea principal, en una frase? (o /saltar)")
        return True

    def respuesta(self, texto: str) -> bool:
        g = self.datos.get("generacion_actual")
        if not g:
            return False
        frase = texto.strip()
        try:
            cli = self.cli or api.cliente()
            params = peticiones.generacion(self.cfg, g, frase)
            msg = cli.messages.create(**params)
            consumos.apuntar(self.cfg, trabajo="generacion", modelo=params["model"],
                             uso=consumos.uso_de_respuesta(msg.usage), lote=False, id_peticion=getattr(msg, "id", ""))
            r = peticiones.json_de_respuesta(msg)
            frase = (r.get("frase") or frase).strip()
            nota = r.get("nota") if r.get("nota") in repaso.NOMBRE_NOTA else "dificil"
            self.tg.enviar(f"{repaso.NOMBRE_NOTA[nota]}. {r.get('comentario', '')}\n\n"
                           f"La idea del robot: {g['idea_robot']}\n\nTu frase queda en la ficha.")
        except Exception as e:  # noqa: BLE001 - sin API: se enseña la del robot y se guarda la suya
            self.tg.enviar(f"No puedo comentarla ahora ({type(e).__name__}). La idea del robot:\n\n"
                           f"{g['idea_robot']}\n\nTu frase queda en la ficha.")
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            est.añadir_cola(self.cfg, "frases", [{"libro": g["libro"], "cap_id": g["cap_id"], "frase": frase}])
        self.datos["generacion_actual"] = None
        self.preguntar()
        return True

    def saltar(self) -> bool:
        if not self.datos.get("generacion_actual"):
            return False
        self.datos["generacion_actual"] = None
        self.tg.enviar("Saltada.")
        self.preguntar()
        return True


def ideas_por_revisar(cfg: Config) -> int:
    n = 0
    if cfg.dir_ideas.exists():
        for p in cfg.dir_ideas.glob("*.md"):
            if str(notas.leer(p).props.get("estado") or "") in ("nueva", "borrador"):
                n += 1
    return n


# ---------- el examen del sábado ----------

class ExamenSesion:
    """5 de test (botones «x:A»…) + 2 abiertas (relacionar y Feynman), una a una."""

    def __init__(self, cfg: Config, tg: Telegram, datos: dict[str, Any], cli=None, ahora: datetime | None = None):
        self.cfg, self.tg, self.datos, self.cli = cfg, tg, datos, cli
        self.ahora = ahora

    def _ahora(self) -> datetime:
        return self.ahora or datetime.now(timezone.utc)

    def empezar(self) -> bool:
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            d = examen.cargar(self.cfg)
            a = d.get("actual")
            if not a or not a.get("preguntas"):
                return False
            a["en_curso"] = True
            examen.guardar(self.cfg, d)
        q = a["preguntas"]
        cola = [{"tipo": "test", **x} for x in q["test"]] + [{**x} for x in q["abiertas"]]
        self.datos["examen"] = {"tema": a["tema"], "cola": cola, "total": len(cola), "hechas": 0, "puntos": 0.0,
                                "fallos": [], "actual": None}
        self.tg.enviar(f"📝 Examen semanal: «{a['tema']}». {len(cola)} preguntas: "
                       f"{len(q['test'])} de test y {len(q['abiertas'])} para contestar con tus palabras.")
        self.siguiente()
        return True

    def siguiente(self) -> None:
        x = self.datos.get("examen")
        if not x:
            return
        if not x["cola"]:
            return self._terminar()
        q = x["cola"].pop(0)
        num = x["hechas"] + 1
        if q["tipo"] == "test":
            texto = f"Examen {num}/{x['total']}\n\n{q['pregunta']}\n\n" + "\n".join(
                f"{LETRAS[i]}) {o}" for i, o in enumerate(q["opciones"]))
            msg = self.tg.enviar(texto, [[(LETRAS[i], f"x:{LETRAS[i]}") for i in range(4)]])
            x["actual"] = {**q, "mensaje": (msg or {}).get("message_id")}
        else:
            que = "explícaselo a alguien de 10 años" if q["tipo"] == "feynman" else "relaciona"
            self.tg.enviar(f"Examen {num}/{x['total']} · {que}\n\n{q['pregunta']}")
            x["actual"] = q

    def _repasar(self, ideas: list[str], nota: str, modo_: str) -> None:
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            banco = repaso.cargar(self.cfg)
            for t in ideas:
                iid = f"idea:{t}"
                if iid in banco["items"] and not banco["items"][iid].get("pausada"):
                    repaso.repasar(banco, iid, nota, f"examen-{modo_}", float(self.cfg.sec("repaso").get("retencion", 0.9)),
                                   self._ahora())
            repaso.guardar(self.cfg, banco)

    def _cerrar(self, puntos: float, nota: str) -> None:
        x = self.datos["examen"]
        q = x["actual"]
        x["hechas"] += 1
        x["puntos"] += puntos
        if puntos < 1:
            x["fallos"].extend(t for t in q.get("ideas", []) if t not in x["fallos"])
        self._repasar(q.get("ideas", []), nota, q["tipo"])
        x["actual"] = None

    def boton(self, dato: str) -> str:
        x = self.datos.get("examen")
        q = (x or {}).get("actual")
        if not q:
            return "Esa pregunta ya no está activa."
        if dato.startswith("x:") and q["tipo"] == "test":
            bien = LETRAS.index(dato[2:3]) == q["correcta"]
            if q.get("mensaje"):
                self.tg.quitar_botones(q["mensaje"])
            self.tg.enviar(("✅ Bien. " if bien else f"❌ Era la {LETRAS[q['correcta']]}) {q['opciones'][q['correcta']]}. ")
                           + q.get("explicacion", ""))
            self._cerrar(1.0 if bien else 0.0, "bien" if bien else "otra_vez")
            self.siguiente()
            return "Bien" if bien else "No"
        if dato.startswith("y:") and q.get("tipo") == "autonota":
            nota = dato[2:]
            if q.get("mensaje"):
                self.tg.quitar_botones(q["mensaje"])
            x["actual"] = q["pregunta_original"]
            self._cerrar({"otra_vez": 0, "dificil": 0.5, "bien": 1, "facil": 1}[nota], nota)
            self.siguiente()
            return repaso.NOMBRE_NOTA[nota]
        return "Esa pregunta ya no está activa."

    def respuesta(self, texto: str) -> bool:
        x = self.datos.get("examen")
        q = (x or {}).get("actual")
        if not q or q["tipo"] not in ("relacionar", "feynman"):
            return False
        item = {"pregunta": q["pregunta"], "respuesta": q["respuesta"], "texto": ""}
        try:
            cli = self.cli or api.cliente()
            params = peticiones.corregir(self.cfg, item, texto, q["tipo"].upper())
            msg = cli.messages.create(**params)
            consumos.apuntar(self.cfg, trabajo="examen-corregir", modelo=params["model"],
                             uso=consumos.uso_de_respuesta(msg.usage), lote=False, id_peticion=getattr(msg, "id", ""))
            r = peticiones.json_de_respuesta(msg)
            nota = r["nota"] if r.get("nota") in repaso.NOTAS else "dificil"
            self.tg.enviar(f"{repaso.NOMBRE_NOTA[nota]}. {r.get('comentario', '')}\n\nRespuesta: {q['respuesta']}")
            self._cerrar({"otra_vez": 0, "dificil": 0.5, "bien": 1, "facil": 1}[nota], nota)
            self.siguiente()
        except Exception as e:  # noqa: BLE001
            msg = self.tg.enviar(f"No puedo corregirla ahora ({type(e).__name__}). La respuesta era:\n\n{q['respuesta']}"
                                 "\n\n¿Qué tal te ha ido?",
                                 [[(repaso.NOMBRE_NOTA[k], f"y:{k}") for k in ("otra_vez", "dificil", "bien", "facil")]])
            x["actual"] = {"tipo": "autonota", "pregunta_original": q, "mensaje": (msg or {}).get("message_id")}
        return True

    def _terminar(self) -> None:
        x = self.datos["examen"]
        texto = f"🏁 Examen «{x['tema']}»: {x['puntos']:g} de {x['total']}."
        if x["fallos"]:
            texto += "\n\nRepasa:\n" + "\n".join(f"• {t}" for t in x["fallos"])
        else:
            texto += " ¡Todo bien!"
        self.tg.enviar(texto)
        with Bloqueo(self.cfg.bloqueo_escritura, espera=30):
            d = examen.cargar(self.cfg)
            if d.get("actual"):
                d["actual"].update({"hecho": True, "en_curso": False})
                d.setdefault("historial", []).append({"tema": x["tema"], "fecha": self._ahora().date().isoformat(),
                                                      "puntos": x["puntos"], "total": x["total"], "fallos": x["fallos"]})
                examen.guardar(self.cfg, d)
        self.datos["examen"] = None


# ---------- atender mensajes y botones ----------

def atender(cfg: Config, tg: Telegram, actualizacion: dict, datos: dict[str, Any] | None = None,
            cli=None, rnd=None, ahora=None) -> str | None:
    """Atiende un mensaje o un botón. Devuelve un texto que mandar (o None)."""
    datos = datos if datos is not None else _cargar(cfg)
    rep = Repaso(cfg, tg, datos, cli, rnd, ahora)
    exa = ExamenSesion(cfg, tg, datos, cli, ahora)
    gen = Generacion(cfg, tg, datos, cli, (ahora.date() if ahora else None))
    boton = actualizacion.get("callback_query")
    if boton:
        if boton.get("message", {}).get("chat", {}).get("id") != tg.chat_lector:
            return None
        dato = boton.get("data", "")
        aviso = exa.boton(dato) if dato[:2] in ("x:", "y:") else rep.boton(dato)
        try:
            tg.contestar_boton(boton["id"], aviso)
        except Exception:  # noqa: BLE001
            pass
        return None
    mensaje = actualizacion.get("message")
    if not mensaje:
        return None
    if mensaje.get("chat", {}).get("id") != tg.chat_lector:
        return None  # solo el chat del lector
    texto = (mensaje.get("text") or "").strip()
    if not texto:
        return "Solo entiendo texto (para contestar en voz, usa el teclado de voz del móvil)."
    if not texto.startswith("/"):
        if exa.respuesta(texto) or rep.respuesta(texto) or gen.respuesta(texto):
            return None
        return "No hay ninguna pregunta esperando respuesta.\n" + AYUDA
    partes = texto.split()
    orden = partes[0].split("@")[0].lower()
    args = partes[1:]
    if orden == "/estado":
        return resumen(cfg)
    if orden in ("/start", "/ayuda", "/help"):
        return AYUDA
    if orden == "/repaso":
        mazo = None
        if args:
            a = " ".join(args)
            if _norm(a) in ("biblioteca", "libros"):
                mazo = "biblioteca"
            elif _norm(a) in ("tecnicos", "tecnico"):
                mazo = "tecnicos"
            elif _norm(a) == "estudio":
                mazo = "estudio"
            else:
                asig = _buscar_asignatura(cfg, a)
                if not asig:
                    return f"No encuentro la asignatura «{a}». Tengo: {', '.join(_asignaturas(cfg)) or 'ninguna'}."
                mazo = f"estudio/{asig}"
        rep.empezar(mazo)
        return None
    if orden == "/saltar":
        if (datos.get("examen") or {}).get("actual"):
            x = datos["examen"]
            q = x["actual"]
            if q.get("mensaje"):
                tg.quitar_botones(q["mensaje"])
            x["actual"] = None
            x["total"] -= 1
            exa.siguiente()
        elif (datos.get("sesion") or {}).get("actual"):
            rep.saltar()
        elif not gen.saltar():
            return "No hay ninguna pregunta que saltar."
        return None
    if orden == "/examen" and not args:
        d = examen.cargar(cfg)
        a = d.get("actual")
        if not a:
            return "No hay examen esta semana todavía (el tema sale el miércoles)."
        return (f"Examen del {a['fecha']}: «{a['tema']}»." + (" Ya está preparado." if a.get("preguntas") else
                " Se prepara la víspera por la noche.") + ("" if not a.get("hecho") else " Ya lo hiciste."))
    if orden == "/parar":
        datos["sesion"] = None
        return "Repaso parado."
    if orden == "/examen":
        if len(args) < 2:
            return "Uso: /examen <asignatura> <AAAA-MM-DD>"
        try:
            fecha = date.fromisoformat(args[-1])
        except ValueError:
            return "La fecha, como AAAA-MM-DD (p. ej. 2027-01-20)."
        asig = _buscar_asignatura(cfg, " ".join(args[:-1]))
        if not asig:
            return f"No encuentro la asignatura «{' '.join(args[:-1])}». Tengo: {', '.join(_asignaturas(cfg)) or 'ninguna'}."
        datos.setdefault("examenes", {})[asig] = fecha.isoformat()
        return f"Modo examen: {asig} hasta el {fecha:%d-%m-%Y}. Primero sus preguntas y más exigencia."
    if orden == "/examenes":
        ex = {a: f for a, f in datos.get("examenes", {}).items() if f >= date.today().isoformat()}
        return "\n".join(f"{a}: {f}" for a, f in sorted(ex.items(), key=lambda kv: kv[1])) or "Ningún examen apuntado."
    if orden == "/resumen":
        if not args:
            return "Uso: /resumen <asignatura>"
        asig = _buscar_asignatura(cfg, " ".join(args), _zotero_asignaturas(cfg))
        if not asig:
            return f"No encuentro la asignatura «{' '.join(args)}»."
        datos.setdefault("pedidos", []).append({"tipo": "resumen", "asignatura": asig})
        return f"Apuntado: esta noche hago el resumen de {asig}."
    if orden == "/pausa":
        cfg.pausa.parent.mkdir(parents=True, exist_ok=True)
        cfg.pausa.write_text("Robot en pausa (desde Telegram). Borra este fichero o escribe /seguir.\n",
                             encoding="utf-8")
        return "⏸ Robot en pausa. /seguir para reanudar."
    if orden == "/seguir":
        if cfg.pausa.exists():
            cfg.pausa.unlink()
        return "▶ Robot en marcha."
    return "No conozco esa orden.\n" + AYUDA


def _zotero_asignaturas(cfg: Config) -> list[str]:
    """Las asignaturas de estudio según la última copia de Zotero (para /resumen sin tarjetas)."""
    base = cfg.copia_zotero / "zotero.sqlite"
    if not base.exists():
        return []
    import sqlite3

    con = sqlite3.connect(f"file:{base.as_posix()}?mode=ro", uri=True)
    try:
        raiz = cfg.sec("zotero").get("coleccion_estudio", "Estudio")
        return [n for (n,) in con.execute(
            "select c.collectionName from collections c join collections p on c.parentCollectionID = p.collectionID "
            "where p.collectionName = ?", (raiz,))]
    finally:
        con.close()


# ---------- lo programado: aviso de la mañana y repaso ----------

def _toca(hora: str, ultimo: str | None, ahora: datetime) -> bool:
    hh, mm = (int(x) for x in hora.split(":"))
    return ultimo != ahora.date().isoformat() and (ahora.hour, ahora.minute) >= (hh, mm)


def programado(cfg: Config, tg: Telegram, datos: dict[str, Any], ahora: datetime | None = None, cli=None,
               rnd=None) -> None:
    ahora = ahora or datetime.now().astimezone()
    if cfg.pausa.exists():
        return
    hora_aviso = cfg.sec("aviso").get("hora", "08:00")
    if _toca(hora_aviso, datos.get("ultimo_aviso"), ahora):
        with Bloqueo(cfg.bloqueo_escritura, espera=30):
            avisos = est.sacar_avisos(cfg)
        pendientes = ideas_por_revisar(cfg)
        if avisos or pendientes:
            texto = "☀️ Lo que hizo el robot:\n\n" + "\n\n".join(avisos) if avisos else "☀️ Buenos días."
            if pendientes:
                texto += f"\n\n💡 Tienes {pendientes} idea{'s' if pendientes != 1 else ''} por revisar."
            tg.enviar(texto)
        datos["ultimo_aviso"] = ahora.date().isoformat()
        # El miércoles, el tema del examen del sábado.
        conf = cfg.sec("examen")
        if cfg.trabajos.get("repaso") and ahora.weekday() == int(conf.get("dia_anuncio", 2)):
            with Bloqueo(cfg.bloqueo_escritura, espera=30):
                d = examen.cargar(cfg)
                ya = (d.get("actual") or {}).get("anunciado") == ahora.date().isoformat()
                mensaje = None if ya else examen.anunciar(cfg, d, ahora.date())
                examen.guardar(cfg, d)
            if mensaje:
                tg.enviar(mensaje)
        Generacion(cfg, tg, datos, cli, ahora.date()).preguntar()
    if cfg.trabajos.get("repaso"):
        conf = cfg.sec("examen")
        with Bloqueo(cfg.bloqueo_escritura, espera=30):
            d = examen.cargar(cfg)
        if not datos.get("examen") and examen.toca_examen(d, ahora, conf.get("hora", "12:00")):
            ExamenSesion(cfg, tg, datos, cli).empezar()
    if cfg.trabajos.get("repaso") and _toca(cfg.sec("repaso").get("hora", "20:44"), datos.get("ultimo_repaso"), ahora):
        datos["ultimo_repaso"] = ahora.date().isoformat()
        Repaso(cfg, tg, datos, cli, rnd).empezar(automatico=True)


def una_vuelta(cfg: Config, tg: Telegram, espera: int = 50, cli=None) -> None:
    datos = _cargar(cfg)
    offset = _leer_offset(cfg)
    for act in tg.recibir(offset, espera=espera):
        try:
            respuesta = atender(cfg, tg, act, datos, cli)
            if respuesta:
                tg.enviar(respuesta)
        finally:
            _guardar_offset(cfg, act["update_id"] + 1)
            _guardar(cfg, datos)
    programado(cfg, tg, datos, cli=cli)
    _guardar(cfg, datos)


def ejecutar(cfg: Config) -> int:
    try:
        with Bloqueo(cfg.dir_datos / "bot.lock", espera=0):
            tg = Telegram.desde_entorno()
            print("Bot en marcha. Ctrl+C para pararlo.")
            while True:
                try:
                    una_vuelta(cfg, tg, espera=25)
                except KeyboardInterrupt:
                    raise
                except Exception as e:  # noqa: BLE001 - sin conexión: se espera y se sigue
                    print(f"Fallo pasajero del bot: {type(e).__name__}: {e}")
                    time.sleep(30)
    except Ocupado:
        print("El bot ya está en marcha en otro proceso.")
        return 0
    except KeyboardInterrupt:
        return 0
