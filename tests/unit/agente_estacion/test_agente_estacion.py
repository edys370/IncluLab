"""Tests unitarios del agente de estación Jetson (RF-20, RF-21, RF-25, RF-43, RNF-15)."""

from unittest.mock import MagicMock

import httpx
import pytest

from app.agente_estacion.heartbeat import HeartbeatClient
from app.agente_estacion.mediciones import MedicionesClient, MedicionesPayload
from app.agente_estacion.parada import ParadaEmergenciaController
from app.agente_estacion.registro import RegistroEstacionClient, RegistroEstacionError


def _mock_httpx_client(monkeypatch, fake_resp: MagicMock | None = None, side_effect=None):
    fake_client = MagicMock()
    if side_effect is not None:
        fake_client.post.side_effect = side_effect
    else:
        fake_client.post.return_value = fake_resp

    ctx = MagicMock()
    ctx.__enter__.return_value = fake_client
    ctx.__exit__.return_value = False
    monkeypatch.setattr(httpx, "Client", MagicMock(return_value=ctx))
    return fake_client


def test_registro_estacion_client_ok_y_error(monkeypatch) -> None:
    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "estacion_id": "est-123",
        "estado": "online",
        "registrado_en": "2026-11-30T20:00:00Z",
    }
    _mock_httpx_client(monkeypatch, fake_resp=fake_resp)

    client = RegistroEstacionClient("https://localhost", token="tok-abc")
    res = client.registrar(nombre="Jetson-01", ip="192.168.1.50", version_agente="1.0.0")
    assert res.estacion_id == "est-123"
    assert res.estado == "online"

    _mock_httpx_client(monkeypatch, side_effect=httpx.ConnectError("sin conexión"))
    with pytest.raises(RegistroEstacionError):
        client.registrar(nombre="Jetson-01", ip="192.168.1.50", version_agente="1.0.0")


def test_heartbeat_client_enviar(monkeypatch) -> None:
    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {
        "estacion_id": "est-123",
        "estado": "online",
        "ultimo_heartbeat": "2026-11-30T20:05:00Z",
    }
    fake_client = _mock_httpx_client(monkeypatch, fake_resp=fake_resp)

    hb = HeartbeatClient("https://localhost", token="tok-abc").enviar("est-123")
    assert hb.estacion_id == "est-123"
    assert hb.estado == "online"
    fake_client.post.assert_called_once()


def test_parada_emergencia_controller_activar_parada(monkeypatch) -> None:
    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.json.return_value = {"ejecucion_id": "ejec-999"}
    _mock_httpx_client(monkeypatch, fake_resp=fake_resp)

    cleanup_called = False

    def _cleanup() -> None:
        nonlocal cleanup_called
        cleanup_called = True

    controller = ParadaEmergenciaController("https://localhost", token="tok-abc")
    controller.register_cleanup(_cleanup)
    resultado = controller.activar_parada("est-123")

    assert cleanup_called is True
    assert controller.detenida is True
    assert resultado.detenida is True
    assert resultado.notificado_api is True
    assert resultado.latencia_ms < 1000
    assert resultado.ejecucion_id == "ejec-999"


def test_mediciones_client_enviar_y_respaldo_local(monkeypatch, tmp_path) -> None:
    fake_resp = MagicMock()
    fake_resp.status_code = 200
    fake_resp.raise_for_status.return_value = None
    fake_resp.json.return_value = {"guardado": True}
    _mock_httpx_client(monkeypatch, fake_resp=fake_resp)

    payload = MedicionesPayload(
        ejecucion_id="ejec-001",
        fps_promedio=28.5,
        frames_procesados=57,
        duracion_real_seg=2.0,
        rango_movimiento_grados={"hombro_izq": 95.0},
    )
    client = MedicionesClient(
        "https://localhost",
        token="tok-abc",
        fallback_dir=str(tmp_path),
    )
    assert client.enviar("est-123", payload) is True

    # Fallo de red -> respalda localmente y retorna False
    _mock_httpx_client(monkeypatch, side_effect=httpx.ConnectError("red caída"))
    assert client.enviar("est-123", payload) is False
    respaldo = tmp_path / "est-123_ejec-001.json"
    assert respaldo.exists()
