"""La pasada de la noche: tarea «Conocimiento API» (22:30, 23:30 y al encender el PC).

Orden de cada pasada:
1. `PAUSA.md` → nada. Bloqueo: una pasada a la vez.
2. Modo «acumulando»: una prueba mínima por noche; si la API no ha vuelto, nada más.
3. Recoger los lotes terminados → resultados en `datos/resultados/` («por aplicar»).
4. Aplicar lo pendiente: escribir en la bóveda (si una nota está ocupada, la noche siguiente).
5. Trabajos encendidos en `config.toml`:
   - `capitulos`: Zotero y dictados de papel → avance, fichas nuevas, capítulos, ampliaciones, mapas;
   - `estudio`: subrayados nuevos de estudio → tarjetas; resúmenes pedidos por Telegram;
   - `repaso`: el banco al día con la bóveda; preguntas de test que falten.
6. Un solo lote con todo (con los topes) y el estado guardado.

Con `--simular` se prepara y se cuenta todo, pero no se manda nada, no se escribe en la bóveda
ni se avisa.
"""

from __future__ import annotations

import json
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import (acumulando, api, avance, consumos, estudio, escribir, estado as est, examen, libros, lote,
               mantenimiento as mant, notas, peticiones, repaso, zotero)
from .bloqueo import Bloqueo, Ocupado
from .config import Config
from .registro import ahora
from .salida import Salida

TRABAJOS_PROGRAMADOS: set[str] = {"capitulos", "estudio", "repaso", "mantenimiento"}
INTENTOS = 2  # un resultado que falla al escribirse se reintenta; luego se aparta


def resumen(cfg: Config) -> str:
    """El estado en pocas líneas, para la pantalla y para /estado en Telegram."""
    e = est.cargar(cfg.estado)
    lineas = []
    if cfg.pausa.exists():
        lineas.append("⏸ En pausa (existe PAUSA.md).")
    acu = e.get("acumulando")
    if acu:
        lineas.append(f"Sin API desde {acu['desde']} ({acu['motivo']}). Debería volver {acu['vuelve']}.")
    else:
        lineas.append("API: sin problemas conocidos.")
    lineas.append(f"Gasto del mes (consumos.csv): {consumos.gastado_mes(cfg):.2f} $ "
                  f"de {cfg.tope_mes_usd:.0f} $. Tope por noche: {cfg.tope_noche_usd:.0f} $.")
    encendidos = [k for k, v in cfg.trabajos.items() if v]
    lineas.append("Trabajos encendidos: " + (", ".join(encendidos) if encendidos else "ninguno"))
    if e.get("lotes"):
        lineas.append(f"Lotes en vuelo: {len(e['lotes'])}.")
    if e.get("por_aplicar"):
        lineas.append(f"Resultados por escribir: {len(e['por_aplicar'])}.")
    for libro, el in sorted(e.get("libros", {}).items()):
        if el.get("en_vuelo"):
            lineas.append(f"En el lote: {libro} ({', '.join(el['en_vuelo'])}).")
    return "\n".join(lineas)


def ejecutar(cfg: Config, simular: bool = False, cli=None, telegram=None) -> int:
    if cfg.pausa.exists():
        print("En pausa: existe PAUSA.md. No se hace nada.")
        return 0
    salida = Salida(cfg, simular=simular, telegram=telegram)
    try:
        with Bloqueo(cfg.bloqueo_noche, espera=0):
            return _pasada(cfg, salida, cli)
    except Ocupado:
        print("Ya hay otra pasada de la noche en marcha. Esta no hace nada.")
        return 0


def _pasada(cfg: Config, salida: Salida, cli) -> int:
    cuando = ahora()
    e = est.cargar(cfg.estado)
    puesta_al_dia = False

    # 1. Modo «acumulando».
    if e.get("acumulando"):
        volvio = acumulando.noche(cfg, e, salida, cli=cli, cuando=cuando)
        if not volvio:
            _guardar(cfg, e, salida)
            return 0
        puesta_al_dia = True

    encendidos = [k for k, v in cfg.trabajos.items() if v]
    no_existen = [k for k in encendidos if k not in TRABAJOS_PROGRAMADOS]
    if no_existen:
        salida.apuntar(f"Encendido en config.toml, pero aún no existe: {', '.join(no_existen)}. No se hace.")
    a_hacer = [k for k in encendidos if k in TRABAJOS_PROGRAMADOS]

    # 2. Recoger lotes.
    if e.get("lotes") and not salida.simular:
        print(f"Lotes en vuelo: {len(e['lotes'])}. Mirando si han terminado…")
        try:
            rec = lote.recoger(cfg, e, cli=cli, cuando=cuando)
        except Exception as ex:  # noqa: BLE001
            r = api.clasificar_excepcion(ex)
            salida.apuntar(f"No se han podido recoger los lotes ({r.texto()}): la siguiente pasada.")
            rec = None
        if rec:
            _guardar_resultados(cfg, e, rec, salida, cuando)

    # 3. Aplicar lo pendiente (resultados de la API y las frases del lector de Telegram).
    if e.get("por_aplicar") and not salida.simular:
        _aplicar(cfg, e, salida)
    if not salida.simular:
        _escribir_frases(cfg, salida)

    if not a_hacer:
        hoy = cuando.date().isoformat()
        if salida.simular or e.get("ultimo_sin_trabajo") != hoy:
            salida.apuntar("Sin trabajo: no se llama a la API (0 $).", cuando)
            e["ultimo_sin_trabajo"] = hoy
        _guardar(cfg, e, salida)
        return 0

    # 4. Preparar las peticiones de esta noche.
    lista: list[peticiones.Peticion] = []
    marcar: list[tuple[str, Any]] = []  # qué marcar «en vuelo» si el lote sale
    docs_libros: list[zotero.Documento] = []
    docs_estudio: list[zotero.Documento] = []
    if ("capitulos" in a_hacer or "estudio" in a_hacer) and cfg.zotero:
        try:
            base = zotero.copiar_base(cfg)
            conf = cfg.sec("zotero")
            if "capitulos" in a_hacer:
                docs_libros = zotero.leer(cfg, base, conf.get("coleccion_libros", "Libros"))
            if "estudio" in a_hacer:
                docs_estudio = zotero.leer(cfg, base, conf.get("coleccion_estudio", "Estudio"))
        except Exception as ex:  # noqa: BLE001
            salida.apuntar(f"Zotero no se ha podido leer ({type(ex).__name__}: {ex}): la siguiente pasada.")
    if "capitulos" in a_hacer:
        _preparar_capitulos(cfg, e, docs_libros, cuando, salida, lista, marcar)
    if "estudio" in a_hacer:
        _preparar_estudio(cfg, e, docs_estudio, salida, lista, marcar)
    if "mantenimiento" in a_hacer:
        _IGNORAR.clear()
        _preparar_mantenimiento(cfg, e, salida, lista, marcar, cli)
        e["mant"]["ignorados"].extend(x for x in _IGNORAR if x not in e["mant"]["ignorados"])
    if "repaso" in a_hacer:
        _preparar_repaso(cfg, e, salida, lista, marcar)
        _preparar_examen(cfg, cuando, salida, lista, marcar)

    # 5. Mandar.
    if lista:
        gastado = consumos.gastado_desde(cfg, cuando.replace(hour=0, minute=0, second=0, microsecond=0))
        envio = lote.mandar(cfg, lista, gastado, sin_tope_noche=puesta_al_dia, simular=salida.simular, cli=cli)
        if envio.error:
            if envio.error.tipo == api.Tipo.SIN_API:
                acumulando.entrar(cfg, e, envio.error, salida, cuando)
            else:
                salida.apuntar(f"El lote no se ha podido mandar ({envio.error.texto()}): la siguiente pasada.")
        elif salida.simular:
            for p in envio.mandadas:
                salida.apuntar(f"Mandaría {p.custom_id} ({p.trabajo}) {_describir(p)}")
            for p in envio.esperan:
                salida.apuntar(f"No cabe esta noche: {p.custom_id} ({p.trabajo}) {_describir(p)}")
            salida.apuntar(f"Estimado: {envio.estimado:.2f} $ ({len(envio.mandadas)} peticiones).")
        elif envio.mandadas:
            lote.registrar(e, envio, cuando)
            mandados = {p.custom_id for p in envio.mandadas}
            for cid, accion in marcar:
                if cid in mandados:
                    accion()
            salida.apuntar(f"Lote {envio.lote_id}: {len(envio.mandadas)} peticiones, ~{envio.estimado:.2f} $"
                           + (f"; {len(envio.esperan)} esperan a otra noche" if envio.esperan else "") + ".", cuando)
    else:
        hoy = cuando.date().isoformat()
        if salida.simular or e.get("ultimo_sin_trabajo") != hoy:
            salida.apuntar("Nada que mandar esta noche (0 $).", cuando)
            e["ultimo_sin_trabajo"] = hoy

    _guardar(cfg, e, salida)
    return 0


def _describir(p: peticiones.Peticion) -> str:
    m = p.meta
    if p.trabajo == "capitulo":
        return f"«{m['libro']}» {m['cap_id']}{' (ampliación)' if m.get('ampliacion') else ''}"
    if p.trabajo in ("ficha", "mapa"):
        return f"«{m['libro']}»"
    if p.trabajo == "estudio":
        return f"{m['asignatura']} · {m['tema']}"
    if p.trabajo == "test":
        return f"{len(m['ids'])} preguntas"
    return json.dumps(m, ensure_ascii=False)[:80]


# ---------- preparar ----------

def _preparar_capitulos(cfg, e, docs, cuando, salida, lista, marcar):
    plan = avance.unir(avance.planificar_pdf(cfg, e, docs, cuando, salida.simular),
                       avance.planificar_papel(cfg, e, salida.simular))
    for a in plan.avisos:
        salida.apuntar(a)
    if not salida.simular:
        for a in avance.guardar_avances(plan):
            salida.apuntar(a)
    max_ideas = int(cfg.sec("libros").get("max_ideas", 4))
    n = len(lista)
    for libro in plan.fichas_nuevas:
        n += 1
        el = avance.estado_libro(e, libro)
        if el.get("ficha_pedida"):
            continue
        tecnico = any(x.libro == libro and x.tecnico for x in plan.entradas)
        formato = next((x.formato for x in plan.entradas if x.libro == libro), "pdf")
        p = peticiones.ficha(cfg, n, libro, formato, tecnico)
        lista.append(p)
        marcar.append((p.custom_id, lambda el=el: el.__setitem__("ficha_pedida", True)))
    for entrada in plan.entradas:
        ficha = libros.buscar(cfg, entrada.libro)
        if not ficha:
            if salida.simular:
                salida.apuntar(f"Mandaría «{entrada.libro}» {entrada.cap_id} (ficha aún por crear).")
            continue
        n += 1
        p = peticiones.capitulo(cfg, n, entrada, ficha, max_ideas)
        lista.append(p)
        el = avance.estado_libro(e, entrada.libro)
        marca = entrada.origen if entrada.formato == "papel" else entrada.cap_id
        marcar.append((p.custom_id, lambda el=el, m=marca: el["en_vuelo"].append(m)))
    for libro in plan.mapas:
        el = avance.estado_libro(e, libro)
        ficha = libros.buscar(cfg, libro)
        if not ficha or el.get("mapa_en_vuelo"):
            continue
        n += 1
        p = peticiones.mapa(cfg, n, libro, ficha)
        lista.append(p)
        marcar.append((p.custom_id, lambda el=el: el.__setitem__("mapa_en_vuelo", True)))


def _preparar_estudio(cfg, e, docs, salida, lista, marcar):
    n = len(lista) + 100
    for g in estudio.pendientes(cfg, e, docs):
        n += 1
        p = peticiones.estudio_tarjetas(cfg, n, g["asignatura"], g["tema"], g["subrayados"],
                                    estudio.preguntas_existentes(cfg, g["asignatura"], g["tema"]), g["claves"])
        p.meta["clave_doc"] = g["clave"]
        lista.append(p)
        marcar.append((p.custom_id, lambda c=g["claves"]: e["estudio"]["en_vuelo"].extend(c)))
    # Resúmenes pedidos por Telegram (/resumen).
    pedidos = _sacar_pedidos(cfg, salida.simular)
    for asignatura in pedidos:
        contenido = estudio.contenido_resumen(cfg, asignatura, docs)
        if not contenido:
            salida.apuntar(f"Resumen de «{asignatura}»: no hay subrayados.")
            continue
        n += 1
        p = peticiones.estudio_resumen(cfg, n, asignatura, contenido)
        lista.append(p)


def _sacar_pedidos(cfg: Config, simular: bool) -> list[str]:
    ruta = cfg.estado_bot
    if not ruta.exists():
        return []
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        pedidos = [p["asignatura"] for p in datos.get("pedidos", []) if p.get("tipo") == "resumen"]
        if pedidos and not simular:
            datos["pedidos"] = [p for p in datos.get("pedidos", []) if p.get("tipo") != "resumen"]
            ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return pedidos


def _preparar_repaso(cfg, e, salida, lista, marcar):
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        banco = repaso.cargar(cfg)
        cuenta = repaso.sincronizar(cfg, banco)
        if not salida.simular:
            repaso.guardar(cfg, banco)
            repaso.escribir_proximos(cfg, banco)
    if cuenta["altas"] or cuenta["bajas"] or cuenta["cambios"]:
        salida.apuntar(f"Repaso: {cuenta['total']} preguntas ({cuenta['altas']} nuevas, "
                       f"{cuenta['cambios']} cambiadas, {cuenta['bajas']} quitadas).")
    en_vuelo = set(e.setdefault("test_en_vuelo", []))
    faltan = [it for it in repaso.sin_test(banco) if it["id"] not in en_vuelo]
    n = len(lista) + 200
    for i in range(0, len(faltan), 10):
        n += 1
        trozo = faltan[i:i + 10]
        p = peticiones.test(cfg, n, trozo)
        lista.append(p)
        marcar.append((p.custom_id, lambda ids=[t["id"] for t in trozo]: e["test_en_vuelo"].extend(ids)))


def _preparar_mantenimiento(cfg, e, salida, lista, marcar, cli):
    """Fase 2: lo gratis (enlaces, relacionados, rama, Canvas) se hace ya; la criba de nombres
    sin nota, con Haiku directo; conceptos, pensadores y «Qué dice cada autor», en el lote."""
    m = e.setdefault("mant", {})
    for k, v in (("ignorados", []), ("en_vuelo", []), ("que_dice", {}), ("que_dice_en_vuelo", []), ("sinonimos", {})):
        m.setdefault(k, v)
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        b = mant.leer(cfg)
        if not salida.simular:
            avisos = mant.corregir_enlaces(cfg, b)
            if avisos:
                b = mant.leer(cfg)
            avisos += mant.ramas(cfg, b) + mant.reciprocos(cfg, b) + mant.canvas(cfg, b)
            for a in avisos:
                salida.apuntar(a)
    for a in mant.avisos_sueltos(b):
        salida.apuntar(a)
    faltan = {k: v for k, v in mant.sin_nota(b).items() if k not in m["ignorados"] and k not in m["en_vuelo"]}
    n = len(lista) + 400
    if faltan:
        if salida.simular:
            salida.apuntar(f"Mantenimiento: {len(faltan)} nombres sin nota ({', '.join(list(faltan)[:12])}…): "
                           "se cribarían con Haiku.")
        else:
            clasificados = _cribar(cfg, faltan, b, salida, cli)
            conceptos = {k: faltan[k] for k, t in clasificados.items() if t == "concepto"}
            personas = {k: faltan[k] for k, t in clasificados.items() if t == "persona"}
            nombres = list(conceptos) + list(personas)
            for i in range(0, len(nombres), 8):
                trozo = nombres[i:i + 8]
                n += 1
                p = peticiones.mantenimiento(cfg, n, _contenido_mant(cfg, b, trozo, conceptos, personas), trozo)
                lista.append(p)
                marcar.append((p.custom_id, lambda t=trozo: m["en_vuelo"].extend(t)))
    pendientes = [x for x in mant.que_dice_pendientes(cfg, b, m) if x["concepto"] not in m["que_dice_en_vuelo"]]
    for i in range(0, len(pendientes), 4):
        trozo = pendientes[i:i + 4]
        n += 1
        contenido = "\n\n".join(
            f"## {x['concepto']}\n" + "\n".join(f"- ({idea['fuente']}) {idea['titulo']}: {idea['texto'][:600]}"
                                                for idea in x["ideas"]) for x in trozo)
        p = peticiones.que_dice(cfg, n, contenido, {x["concepto"]: x["huella"] for x in trozo})
        lista.append(p)
        marcar.append((p.custom_id, lambda t=[x["concepto"] for x in trozo]: m["que_dice_en_vuelo"].extend(t)))


def _cribar(cfg, faltan, b, salida, cli) -> dict[str, str]:
    """{nombre: concepto|persona} (los «otro» se ignoran para siempre; los sinónimos se añaden
    como alias al concepto que ya existe y la noche siguiente se corrige el enlace)."""
    m = {}
    try:
        cli = cli or api.cliente()
        params = mant.criba_params(cfg, faltan, b)
        msg = cli.messages.create(**params)
        consumos.apuntar(cfg, trabajo="criba", modelo=params["model"], uso=consumos.uso_de_respuesta(msg.usage),
                         lote=False, id_peticion=getattr(msg, "id", ""))
        r = peticiones.json_de_respuesta(msg)
        peticiones.validar(r, peticiones.ESQUEMA_CRIBA)
    except Exception as ex:  # noqa: BLE001 - sin criba esta noche: se reintenta la siguiente
        salida.apuntar(f"Criba de nombres sin hacer ({type(ex).__name__}: {ex}): la siguiente pasada.")
        return {}
    est_m = None
    for x in r["nombres"]:
        nombre = x["nombre"]
        if nombre not in faltan:
            continue
        if x["tipo"] == "concepto" and x.get("sinonimo_de") and x["sinonimo_de"] in b.conceptos:
            ruta = b.conceptos[x["sinonimo_de"]]
            nota = notas.leer(ruta)
            alias = [str(a) for a in nota.props.get("aliases") or []]
            if nombre not in alias:
                try:
                    with Bloqueo(cfg.bloqueo_escritura, espera=60):
                        notas.escribir(ruta, notas.poner_props(nota.texto, {"aliases": alias + [nombre]}), nota.mtime)
                    salida.apuntar(f"«{nombre}» es sinónimo de «{x['sinonimo_de']}»: añadido como alias.")
                except notas.Pisaria:
                    pass
            continue
        if x["tipo"] == "otro":
            est_m = est_m or []
            est_m.append(nombre)
            continue
        m[nombre] = x["tipo"]
    if est_m:
        salida.apuntar(f"Sin nota (no la necesitan): {', '.join(est_m)}.")
        _IGNORAR.extend(est_m)
    return m


_IGNORAR: list[str] = []


def _contenido_mant(cfg, b, nombres, conceptos, personas) -> str:
    ideas = {i["titulo"]: i for i in b.ideas}
    partes = []
    for nombre in nombres:
        tipo = "CONCEPTO" if nombre in conceptos else "PENSADOR"
        d = conceptos.get(nombre) or personas.get(nombre)
        partes.append(f"## {tipo}: {nombre}\n" + "\n".join(
            f"- ({ideas[t]['rama']}, {ideas[t]['fuente']}) {t}: {ideas[t]['texto'][:500]}" for t in d["ideas"] if t in ideas))
    return ("\n\n".join(partes) + "\n\n## Conceptos que ya existen\n" + ", ".join(sorted(b.conceptos)) +
            "\n\n## Temas de cada mapa\n" + mant.secciones_mapas(cfg))


def _preparar_examen(cfg, cuando, salida, lista, marcar):
    """El examen semanal: se prepara desde el viernes (la víspera del sábado)."""
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        datos = examen.cargar(cfg)
    if not examen.toca_preparar(datos, cuando.date()):
        return
    p = examen.peticion(cfg, len(lista) + 300, datos)
    lista.append(p)

    def pedido():
        with Bloqueo(cfg.bloqueo_escritura, espera=60):
            d = examen.cargar(cfg)
            if d.get("actual"):
                d["actual"]["pedido"] = True
                examen.guardar(cfg, d)

    marcar.append((p.custom_id, pedido))


# ---------- recoger y aplicar ----------

def _guardar_resultados(cfg, e, rec: lote.Recogida, salida, cuando):
    carpeta = cfg.dir_datos / "resultados"
    carpeta.mkdir(parents=True, exist_ok=True)
    for cid, datos, js in rec.buenos:
        nombre = f"{cuando:%Y%m%d-%H%M}-{cid}.json"
        (carpeta / nombre).write_text(json.dumps({"datos": datos, "resultado": js}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
        e["por_aplicar"].append({"fichero": nombre, "trabajo": datos["trabajo"], "intentos": 0})
    sin_api = None
    for cid, datos, r in rec.fallidos:
        _soltar(e, datos)
        if r.tipo == api.Tipo.FALLO and datos["trabajo"] == "capitulo":
            m = datos["meta"]
            el = avance.estado_libro(e, m["libro"])
            marca = m["origen"] if m.get("formato") == "papel" else m["cap_id"]
            el.setdefault("fallos", {})[marca] = el.get("fallos", {}).get(marca, 0) + 1
        if r.tipo == api.Tipo.SIN_API:
            sin_api = r
        salida.apuntar(f"Petición {cid} ({datos['trabajo']}) sin resultado: {r.texto()}. "
                       + ("Se vuelve a preparar." if r.tipo != api.Tipo.FALLO else "Se aparta."))
        if r.tipo == api.Tipo.FALLO:
            e["aviso"].append(f"⚠ No se pudo procesar {datos['trabajo']} {json.dumps(_corto(datos['meta']), ensure_ascii=False)}: {r.texto()[:200]}")
    if sin_api:
        acumulando.entrar(cfg, e, sin_api, salida, cuando)
    if rec.buenos or rec.fallidos:
        salida.apuntar(f"Recogido: {len(rec.buenos)} resultados, {len(rec.fallidos)} sin resultado; "
                       f"{rec.gasto:.2f} $.", cuando)


def _corto(meta: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in meta.items() if k in ("libro", "cap_id", "asignatura", "tema")}


def _soltar(e: dict[str, Any], datos: dict[str, Any]) -> None:
    """Quita lo que iba en el lote de «en vuelo», para prepararlo otra vez."""
    m, t = datos["meta"], datos["trabajo"]
    if t == "capitulo":
        el = avance.estado_libro(e, m["libro"])
        marca = m["origen"] if m.get("formato") == "papel" else m["cap_id"]
        if marca in el["en_vuelo"]:
            el["en_vuelo"].remove(marca)
    elif t == "ficha":
        avance.estado_libro(e, m["libro"])["ficha_pedida"] = False
    elif t == "mapa":
        avance.estado_libro(e, m["libro"])["mapa_en_vuelo"] = False
    elif t == "test":
        e["test_en_vuelo"] = [i for i in e.get("test_en_vuelo", []) if i not in m["ids"]]
    elif t == "estudio":
        e["estudio"]["en_vuelo"] = [c for c in e["estudio"]["en_vuelo"] if c not in m["claves"]]
    elif t == "examen":
        d = examen.cargar(cfg)
        if d.get("actual") and d["actual"].get("tema") == m.get("tema"):
            d["actual"]["pedido"] = False
            examen.guardar(cfg, d)
    elif t == "mantenimiento":
        e.setdefault("mant", {}).setdefault("en_vuelo", [])
        e["mant"]["en_vuelo"] = [x for x in e["mant"]["en_vuelo"] if x not in m["nombres"]]
    elif t == "que_dice":
        e.setdefault("mant", {}).setdefault("que_dice_en_vuelo", [])
        e["mant"]["que_dice_en_vuelo"] = [x for x in e["mant"]["que_dice_en_vuelo"] if x not in m["huellas"]]


def _orden(carpeta: Path, pa: dict[str, Any]) -> tuple:
    """Capítulos en el orden del libro (los demás trabajos, después)."""
    try:
        m = json.loads((carpeta / pa["fichero"]).read_text(encoding="utf-8"))["datos"]["meta"]
        return (0 if pa["trabajo"] == "capitulo" else 1, m.get("libro", ""), m.get("orden") or [0, 0])
    except Exception:  # noqa: BLE001
        return (2, "", [0, 0])


def _aplicar(cfg: Config, e: dict[str, Any], salida: Salida) -> None:
    carpeta = cfg.dir_datos / "resultados"
    quedan = []
    for pa in sorted(e["por_aplicar"], key=lambda pa: _orden(carpeta, pa)):
        ruta = carpeta / pa["fichero"]
        try:
            contenido = json.loads(ruta.read_text(encoding="utf-8"))
            with Bloqueo(cfg.bloqueo_escritura, espera=60):
                _aplicar_uno(cfg, e, contenido["datos"], contenido["resultado"], salida)
        except notas.Pisaria as ex:
            salida.apuntar(f"«{Path(str(ex)).name}» cambió hace poco: {pa['fichero']} se escribe en la siguiente pasada.")
            quedan.append(pa)
        except Exception as ex:  # noqa: BLE001
            pa["intentos"] = pa.get("intentos", 0) + 1
            detalle = f"{type(ex).__name__}: {ex}"
            if pa["intentos"] >= INTENTOS:
                salida.apuntar(f"**Apartado** {pa['fichero']} tras {pa['intentos']} intentos: {detalle}")
                e["aviso"].append(f"⚠ Apartado {pa['fichero']}: {detalle[:200]}")
                try:
                    _soltar(e, json.loads(ruta.read_text(encoding="utf-8"))["datos"])
                except Exception:  # noqa: BLE001
                    pass
            else:
                salida.apuntar(f"Error al escribir {pa['fichero']} ({detalle}); se reintenta.\n"
                               + "".join(traceback.format_exc(limit=3)))
                quedan.append(pa)
    e["por_aplicar"] = quedan


def _aplicar_uno(cfg, e, datos, r, salida):
    t, m = datos["trabajo"], datos["meta"]
    if t == "capitulo":
        res = escribir.capitulo(cfg, m, r)
        el = avance.estado_libro(e, m["libro"])
        marca = m["origen"] if m.get("formato") == "papel" else m["cap_id"]
        if marca in el["en_vuelo"]:
            el["en_vuelo"].remove(marca)
        if m.get("formato") == "papel":
            el["dictados"].append(m["origen"])
        else:
            el["vistas"].extend(c for c in m.get("claves", []) if c not in el["vistas"])
        if m.get("fin_libro"):
            el["pide_mapa"] = True
        for a in res.avisos:
            salida.apuntar(a)
        salida.apuntar(f"Escrito «{m['libro']}» {m['cap_id']}: {len(res.ideas)} ideas nuevas, "
                       f"{len(res.ampliadas)} ampliadas.")
        e["aviso"].append(res.resumen)
        if res.generacion:
            e.setdefault("generacion", []).append(res.generacion)
    elif t == "ficha":
        for a in escribir.ficha(cfg, m, r):
            salida.apuntar(a)
        salida.apuntar(f"Ficha completada: «{m['libro']}».")
    elif t == "mapa":
        escribir.mapa(cfg, m, r)
        el = avance.estado_libro(e, m["libro"])
        el.update({"terminado": True, "pide_mapa": False, "mapa_en_vuelo": False})
        e["aviso"].append(f"🏁 Libro terminado: {m['libro']} (mapa del libro en la ficha).")
        salida.apuntar(f"Mapa del libro: «{m['libro']}».")
    elif t == "test":
        banco = repaso.cargar(cfg)
        n = repaso.poner_tests(banco, r.get("preguntas", []))
        repaso.guardar(cfg, banco)
        e["test_en_vuelo"] = [i for i in e.get("test_en_vuelo", []) if i not in m["ids"]]
        salida.apuntar(f"Repaso: {n} preguntas de test nuevas.")
    elif t == "estudio":
        n = estudio.añadir_tarjetas(cfg, m["asignatura"], m["tema"], m.get("clave_doc", "x"), r.get("tarjetas", []))
        e["estudio"]["vistas"].extend(c for c in m["claves"] if c not in e["estudio"]["vistas"])
        e["estudio"]["en_vuelo"] = [c for c in e["estudio"]["en_vuelo"] if c not in m["claves"]]
        salida.apuntar(f"Estudio: {n} tarjetas nuevas de «{m['tema']}».")
        if n:
            e["aviso"].append(f"🗂 Estudio {m['asignatura']}: {n} tarjetas nuevas ({m['tema']}).")
    elif t == "examen":
        d = examen.cargar(cfg)
        a = d.get("actual")
        if not a or a.get("tema") != m.get("tema"):
            salida.apuntar(f"Examen de «{m.get('tema')}» recibido, pero ya no es el de esta semana: se descarta.")
            return
        n = examen.poner_preguntas(d, r, a["ideas"])
        a["pedido"] = False
        examen.guardar(cfg, d)
        salida.apuntar(f"Examen del sábado listo: «{a['tema']}», {n} preguntas.")
    elif t == "mantenimiento":
        hechos = []
        for c in r.get("conceptos", []):
            if c["nombre"] not in m["nombres"]:
                continue
            ruta = cfg.dir_conceptos / f"{notas.nombre_fichero(c['nombre'])}.md"
            if not ruta.exists():
                existentes = {x.stem for x in cfg.dir_conceptos.glob("*.md")}
                c["relacionados"] = [x for x in c.get("relacionados", []) if x in existentes]
                notas.escribir(ruta, mant.nota_concepto(c), nueva=True)
                hechos.append(ruta.stem)
                aviso = mant.poner_en_mapa(cfg, c.get("rama", ""), ruta.stem, c.get("tema_mapa", ""))
                if aviso:
                    salida.apuntar(aviso)
        for a in r.get("autores", []):
            if a["nombre"] not in m["nombres"]:
                continue
            ruta = cfg.dir_autores / f"{notas.nombre_fichero(a['nombre'])}.md"
            if not ruta.exists():
                notas.escribir(ruta, mant.nota_autor(a), nueva=True)
                hechos.append(ruta.stem)
                if a.get("historico"):
                    aviso = mant.poner_en_mapa(cfg, a.get("rama", ""), ruta.stem, "", pensador=True)
                    if aviso:
                        salida.apuntar(aviso)
        em = e.setdefault("mant", {})
        em["en_vuelo"] = [x for x in em.get("en_vuelo", []) if x not in m["nombres"]]
        if hechos:
            salida.apuntar(f"Mantenimiento: notas nuevas: {', '.join(hechos)}.")
            e["aviso"].append(f"🗺 Notas nuevas en la bóveda: {', '.join(hechos)}.")
    elif t == "que_dice":
        em = e.setdefault("mant", {})
        em.setdefault("que_dice", {})
        for c in r.get("conceptos", []):
            if c["concepto"] in m["huellas"]:
                mant.escribir_que_dice(cfg, c["concepto"], c.get("posturas", []), c.get("coinciden", ""))
                em["que_dice"][c["concepto"]] = m["huellas"][c["concepto"]]
                salida.apuntar(f"«Qué dice cada autor» en «{c['concepto']}».")
        em["que_dice_en_vuelo"] = [x for x in em.get("que_dice_en_vuelo", []) if x not in m["huellas"]]
    elif t == "resumen":
        nombre = estudio.escribir_resumen(cfg, m["asignatura"], r.get("markdown", ""))
        e["aviso"].append(f"📝 Resumen de {m['asignatura']} listo: {nombre}")


def _escribir_frases(cfg: Config, salida: Salida) -> None:
    """Las frases del lector («¿cuál es la idea del capítulo?») van a su ficha: «*Tu idea:*»."""
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        frases = est.leer_cola(cfg, "frases")
        if not frases:
            return
        quedan = []
        for f in frases:
            try:
                if escribir.tu_idea(cfg, f["libro"], f["cap_id"], f["frase"]):
                    salida.apuntar(f"Tu idea de «{f['libro']}» {f['cap_id']}, escrita en la ficha.")
                else:
                    salida.apuntar(f"No encuentro el capítulo {f['cap_id']} de «{f['libro']}» para escribir tu idea.")
            except notas.Pisaria:
                quedan.append(f)
        est.poner_cola(cfg, "frases", quedan)


def _guardar(cfg: Config, e: dict, salida: Salida) -> None:
    if salida.simular:
        return
    with Bloqueo(cfg.bloqueo_escritura, espera=60):
        if e.get("aviso"):
            est.añadir_avisos(cfg, e["aviso"])
        e["aviso"] = []
        if e.get("generacion"):
            est.añadir_cola(cfg, "generacion", e["generacion"])
        e["generacion"] = []
        est.guardar(cfg.estado, e)
