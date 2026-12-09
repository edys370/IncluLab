"""Tests TDD del ciclo de vida completo del agente Jetson: registro automático y heartbeat (M4)."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.agente_estacion.registro import RegistroEstacionError, RegistroEstacionResponse
from app.agente_estacion.server import AgenteEstacionConfig, create_agente_app


def test_agente_lifespan_registra_estacion_e_inicia_detiene_heartbeat() -> None:
    """Al iniciar con auto_lifecycle=True registra estación y arranca/detiene HeartbeatRunner."""
    registro_mock = MagicMock()
    registro_mock.registrar.return_value = RegistroEstacionResponse(
        estacion_id="est-reg-99",
        estado="online",
        registrado_en="2026-12-09T12:00:00Z",
    )
    hb_runner_mock = MagicMock()

    cfg = AgenteEstacionConfig(
        api_base_url="http://localhost:8000",
        token="tok-test",
        estacion_id="jetson-fallback",
        nombre="Jetson-Lab-01",
        ip="192.168.1.50",
        version_agente="0.1.0",
    )
    app = create_agente_app(
        config=cfg,
        registro_client=registro_mock,
        heartbeat_runner=hb_runner_mock,
        auto_lifecycle=True,
    )

    with TestClient(app) as client:
        registro_mock.registrar.assert_called_once_with(
            nombre="Jetson-Lab-01",
            ip="192.168.1.50",
            version_agente="0.1.0",
        )
        hb_runner_mock.start.assert_called_once()
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["estacion_id"] == "est-reg-99"

    hb_runner_mock.stop.assert_called_once()


def test_agente_lifespan_fallback_si_registro_falla() -> None:
    """Si el registro falla (offline/RNF-15), el agente arranca igual con estacion_id local."""
    registro_mock = MagicMock()
    registro_mock.registrar.side_effect = RegistroEstacionError("API caída")
    hb_runner_mock = MagicMock()

    cfg = AgenteEstacionConfig(
        api_base_url="http://localhost:8000",
        token="tok-test",
        estacion_id="jetson-local",
    )
    app = create_agente_app(
        config=cfg,
        registro_client=registro_mock,
        heartbeat_runner=hb_runner_mock,
        auto_lifecycle=True,
    )

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["estacion_id"] == "jetson-local"
        hb_runner_mock.start.assert_called_once()

    hb_runner_mock.stop.assert_called_once()


def test_agente_main_pasa_auto_lifecycle_y_arranca_uvicorn(monkeypatch) -> None:
    """main() habilita auto_lifecycle=True y ejecuta uvicorn.run en host:port."""
    import uvicorn

    from app.agente_estacion import __main__ as agente_main

    captured: dict = {}
    fake_app = MagicMock()

    def _fake_create_agente_app(*, config=None, auto_lifecycle=False, **_kwargs):
        captured["config"] = config
        captured["auto_lifecycle"] = auto_lifecycle
        return fake_app

    monkeypatch.setattr(agente_main, "create_agente_app", _fake_create_agente_app)
    monkeypatch.setattr(
        uvicorn,
        "run",
        lambda app, host, port: captured.update({"app": app, "host": host, "port": port}),
    )

    agente_main.main()
    assert captured["auto_lifecycle"] is True
    assert captured["app"] is fake_app
    assert captured["port"] == 8765
