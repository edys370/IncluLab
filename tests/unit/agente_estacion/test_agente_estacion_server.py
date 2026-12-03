"""Tests TDD del servidor WebSocket y empaquetado del agente de estación Jetson (M4)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_pyproject_y_dockerfile_jetson_declaran_dependencias() -> None:
    """Valida extra [jetson] en pyproject.toml y COPY pyproject.toml en Dockerfile.jetson."""
    pyproject_data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    jetson_deps = pyproject_data.get("project", {}).get("optional-dependencies", {}).get("jetson", [])
    joined = "\n".join(jetson_deps)

    assert "opencv-python-headless" in joined
    assert "mediapipe" in joined

    dockerfile = (REPO_ROOT / "Dockerfile.jetson").read_text(encoding="utf-8")
    assert "COPY pyproject.toml" in dockerfile
    assert ".[jetson]" in dockerfile


def test_agente_estacion_main_module_existe() -> None:
    """Valida que app.agente_estacion.__main__ exista y exponga main()."""
    from app.agente_estacion.__main__ import main

    assert callable(main)


def test_agente_estacion_health_y_ws_estado_ejecutar_parada() -> None:
    """Valida /health y comandos WebSocket estado, ejecutar y parada en el agente Jetson."""
    from app.agente_estacion.server import AgenteEstacionConfig, create_agente_app

    mediciones_mock = MagicMock()
    mediciones_mock.enviar.return_value = True

    parada_mock = MagicMock()
    parada_mock.detenida = False
    parada_mock.activar_parada.return_value = MagicMock(
        detenida=True,
        notificado_api=True,
        latencia_ms=12.0,
        ejecucion_id="ej-1",
    )

    runner_mock = MagicMock()
    runner_mock.ejecutar.return_value = MagicMock(
        ejecucion_id="ej-1",
        estado="detenida",
        video_path=None,
        mediciones=MagicMock(
            ejecucion_id="ej-1",
            fps_promedio=0.0,
            frames_procesados=0,
            duracion_real_seg=0.0,
        ),
    )

    config = AgenteEstacionConfig(
        api_base_url="http://localhost:8000",
        token="tok-test",
        estacion_id="est-test-01",
    )
    app = create_agente_app(
        config=config,
        runner=runner_mock,
        mediciones_client=mediciones_mock,
        parada_controller=parada_mock,
    )
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["estacion_id"] == "est-test-01"

    with client.websocket_connect("/ws") as ws:
        ws.send_json({"accion": "estado"})
        resp_estado = ws.receive_json()
        assert resp_estado["ok"] is True
        assert resp_estado["estacion_id"] == "est-test-01"
        assert resp_estado["detenida"] is False

        ws.send_json(
            {
                "accion": "ejecutar",
                "ejecucion_id": "ej-1",
                "caso_id": "caso-1",
                "escenario_id": "esc-1",
                "duracion_seg": 2,
            }
        )
        resp_ejec = ws.receive_json()
        assert resp_ejec["ok"] is True
        assert resp_ejec["ejecucion_id"] == "ej-1"
        assert resp_ejec["mediciones_enviadas"] is True
        runner_mock.ejecutar.assert_called_once()
        mediciones_mock.enviar.assert_called_once()

        ws.send_json({"accion": "parada"})
        resp_parada = ws.receive_json()
        assert resp_parada["ok"] is True
        assert resp_parada["detenida"] is True
        parada_mock.activar_parada.assert_called_once_with("est-test-01")
