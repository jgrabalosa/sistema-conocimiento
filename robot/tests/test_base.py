from datetime import datetime, timedelta, timezone

import pytest

from robot_conocimiento import consumos, estado, registro
from robot_conocimiento.bloqueo import Bloqueo, Ocupado
from robot_conocimiento.config import ENV_CLAVE_API


def test_config_real_se_lee():
    from robot_conocimiento import config

    c = config.cargar(config.RAIZ_REPO / "config.toml")
    assert c.tope_noche_usd == 3.0 and c.tope_mes_usd == 30.0
    assert not c.trabajos["pildoras"], "fase 3, apagada hasta la sesión de formato con el lector"
    assert str(c.pausa).replace("\\", "/").endswith("99 Sistema/API/PAUSA.md")


def test_config_no_lleva_claves():
    from robot_conocimiento import config

    texto = (config.RAIZ_REPO / "config.toml").read_text(encoding="utf-8")
    assert "sk-ant" not in texto
    assert ENV_CLAVE_API in texto  # solo el nombre de la variable


def test_estado_vacio_y_guardado_atomico(cfg):
    e = estado.cargar(cfg.estado)
    assert e["acumulando"] is None and e["lotes"] == []
    e["acumulando"] = {"motivo": "x"}
    estado.guardar(cfg.estado, e)
    assert estado.cargar(cfg.estado)["acumulando"] == {"motivo": "x"}
    assert not cfg.estado.with_suffix(".json.tmp").exists()


def test_registro_añade_sin_borrar(cfg):
    t = datetime(2026, 11, 28, 22, 30).astimezone()
    registro.apuntar(cfg.dir_registro, "uno", t)
    registro.apuntar(cfg.dir_registro, "dos", t)
    texto = (cfg.dir_registro / "2026-11-28.md").read_text(encoding="utf-8")
    assert texto.count("# Registro") == 1
    assert "- 22:30 uno" in texto and "- 22:30 dos" in texto


def test_coste_opus_lote_con_busquedas(cfg):
    # Capítulo del diseño: 35.000 de entrada, 10.000 de salida, con lote → ~0,17 $
    u = consumos.Uso(entrada=35_000, salida=10_000)
    assert consumos.coste(cfg, "claude-opus-5-5", u, lote=True) == pytest.approx(0.17)
    # Las búsquedas no llevan descuento de lote: 3 × 0,01 $
    u.busquedas = 3
    assert consumos.coste(cfg, "claude-opus-5-5", u, lote=True) == pytest.approx(0.20)


def test_coste_cache(cfg):
    u = consumos.Uso(cache_escritura=1_000_000)
    assert consumos.coste(cfg, "claude-opus-5-5", u) == pytest.approx(8.0)  # x2
    u = consumos.Uso(cache_lectura=1_000_000)
    assert consumos.coste(cfg, "claude-opus-5-5", u) == pytest.approx(0.2)  # x0,05 en Opus 5.5
    assert consumos.coste(cfg, "claude-haiku-5-5", u) == pytest.approx(0.05)  # x5 por pasar de 100k


def test_coste_haiku_umbral(cfg):
    corto = consumos.Uso(entrada=100_000, salida=1_000)
    largo = consumos.Uso(entrada=100_001, salida=1_000)
    assert consumos.coste(cfg, "claude-haiku-5-5", corto) == pytest.approx(0.0105)
    assert consumos.coste(cfg, "claude-haiku-5-5", largo) == pytest.approx(
        (100_001 * 0.10 + 1_000 * 0.50) * 5 / 1e6)


def test_consumos_y_topes(cfg):
    ahora = datetime(2026, 11, 28, 22, 30, tzinfo=timezone.utc)
    consumos.apuntar(cfg, trabajo="capitulo", modelo="claude-opus-5-5",
                     uso=consumos.Uso(entrada=35_000, salida=10_000), lote=True, cuando=ahora)
    # el mes pasado no cuenta
    consumos.apuntar(cfg, trabajo="capitulo", modelo="claude-opus-5-5",
                     uso=consumos.Uso(salida=1_000_000), lote=False,
                     cuando=ahora - timedelta(days=40))
    assert consumos.gastado_mes(cfg, ahora) == pytest.approx(0.17)
    assert consumos.cabe(cfg, 2.0, gastado_noche=0.5, hoy=ahora)
    assert not consumos.cabe(cfg, 2.9, gastado_noche=0.5, hoy=ahora)  # tope de la noche
    assert consumos.cabe(cfg, 2.9, gastado_noche=0.5, sin_tope_noche=True, hoy=ahora)
    assert not consumos.cabe(cfg, 29.9, gastado_noche=0, sin_tope_noche=True, hoy=ahora)  # mes


def test_bloqueo_excluye(cfg):
    with Bloqueo(cfg.bloqueo_escritura, espera=0):
        with pytest.raises(Ocupado):
            # flock es por descriptor: un segundo open en el mismo proceso también choca
            with Bloqueo(cfg.bloqueo_escritura, espera=0.2, intervalo=0.05):
                pass
    with Bloqueo(cfg.bloqueo_escritura, espera=0):
        pass  # se ha soltado


def test_ramas_nuevas_y_antiguas():
    from robot_conocimiento import peticiones, examen, mantenimiento
    assert peticiones.RAMAS_APP == ["mente", "filosofia", "productividad", "finanzas", "cuerpo-salud",
                                    "historia", "ciencia"]
    assert peticiones.rama_actual("pensar-mejor") == "mente"
    assert peticiones.rama_actual("sociedad") == "otros"
    assert peticiones.rama_actual("historia") == "historia"
    assert examen.RAMAS_EXAMEN[-1] == "otros" and "tecnico" not in examen.RAMAS_EXAMEN
    assert mantenimiento.MAPAS["cuerpo-salud"] == "Mapa de Cuerpo y salud"
    assert "tecnico" not in mantenimiento.MAPAS


def test_rama_de_cada_idea():
    from robot_conocimiento.escribir import rama_de_idea
    assert rama_de_idea({"rama": ""}, "mente") == "mente"
    assert rama_de_idea({"rama": "finanzas"}, "mente") == "finanzas"
    assert rama_de_idea({"rama": "pensar-mejor"}, "filosofia") == "mente"
    assert rama_de_idea({"rama": "finanzas"}, "tecnico") == "tecnico"
    assert rama_de_idea({"rama": "tecnico"}, "mente") == "mente"
    assert rama_de_idea({"rama": "inventada"}, "historia") == "historia"
