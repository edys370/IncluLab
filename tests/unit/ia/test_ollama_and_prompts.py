"""Tests unitarios de OllamaClient y templates de app/ia/prompts/ (RNF-06, RNF-12, RNF-19)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.ia.ollama_client import OllamaClient, OllamaError, OllamaTimeoutError
from app.ia.prompts import (
    COMPATIBILIDAD_PROMPT_VERSION,
    ENTREVISTA_PROMPT_VERSION,
    FASES_VALIDAS,
    PERFIL_PROMPT_VERSION,
    TEMAS_PROHIBIDOS,
    VARIABLES_PROTEGIDAS,
    build_compatibilidad_explicacion_prompt,
    build_entrevista_pregunta_prompt,
    build_entrevista_resumen_prompt,
    build_perfil_borrador_prompt,
    sanitize_protected_variables,
)


def test_ollama_client_rechaza_host_externo_y_acepta_locales() -> None:
    with pytest.raises(OllamaError):
        OllamaClient(base_url="https://api.openai.com/v1")

    client_local = OllamaClient(base_url="http://127.0.0.1:11434/", default_model="llama3.1:8b")
    assert client_local.base_url == "http://127.0.0.1:11434"


def test_ollama_client_generate_exitoso(monkeypatch) -> None:
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"response": '{"resumen": "ok"}', "model": "llama3.1:8b"}
    fake_resp.raise_for_status.return_value = None

    fake_http = MagicMock()
    fake_http.post.return_value = fake_resp
    fake_cm = MagicMock()
    fake_cm.__enter__.return_value = fake_http
    fake_cm.__exit__.return_value = None

    monkeypatch.setattr(httpx, "Client", lambda timeout: fake_cm)

    client = OllamaClient(base_url="http://localhost:11434")
    res = client.generate("Hola", prompt_version="1.2.0", format_json=True)

    assert res.text == '{"resumen": "ok"}'
    assert res.model == "llama3.1:8b"
    assert res.prompt_version == "1.2.0"
    assert res.latency_ms >= 0.0
    fake_http.post.assert_called_once()


def test_ollama_client_timeout_y_error_http(monkeypatch) -> None:
    fake_http_timeout = MagicMock()
    fake_http_timeout.post.side_effect = httpx.ReadTimeout("timeout")
    cm_timeout = MagicMock()
    cm_timeout.__enter__.return_value = fake_http_timeout
    cm_timeout.__exit__.return_value = None

    monkeypatch.setattr(httpx, "Client", lambda timeout: cm_timeout)

    client = OllamaClient(base_url="http://localhost:11434", timeout_sec=1.5)
    with pytest.raises(OllamaTimeoutError):
        client.generate("Hola")

    fake_http_err = MagicMock()
    fake_http_err.post.side_effect = httpx.ConnectError("connection refused")
    cm_err = MagicMock()
    cm_err.__enter__.return_value = fake_http_err
    cm_err.__exit__.return_value = None

    monkeypatch.setattr(httpx, "Client", lambda timeout: cm_err)
    with pytest.raises(OllamaError):
        client.chat([{"role": "user", "content": "Hola"}])


def test_ollama_client_agenerate_y_healthcheck(monkeypatch) -> None:
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"response": "respuesta async", "model": "llama3.1:8b"}
    fake_resp.raise_for_status.return_value = None

    fake_async_http = MagicMock()
    fake_async_http.post = AsyncMock(return_value=fake_resp)
    cm_async = MagicMock()
    cm_async.__aenter__ = AsyncMock(return_value=fake_async_http)
    cm_async.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr(httpx, "AsyncClient", lambda timeout: cm_async)

    client = OllamaClient(base_url="http://localhost:11434")
    res = asyncio.run(client.agenerate("Prueba async"))
    assert res.text == "respuesta async"

    # Healthcheck True y False
    ok_get = MagicMock(status_code=200)
    http_ok = MagicMock()
    http_ok.get.return_value = ok_get
    cm_ok = MagicMock()
    cm_ok.__enter__.return_value = http_ok
    cm_ok.__exit__.return_value = None
    monkeypatch.setattr(httpx, "Client", lambda timeout: cm_ok)
    assert client.healthcheck() is True

    http_fail = MagicMock()
    http_fail.get.side_effect = httpx.ConnectError("down")
    cm_fail = MagicMock()
    cm_fail.__enter__.return_value = http_fail
    cm_fail.__exit__.return_value = None
    monkeypatch.setattr(httpx, "Client", lambda timeout: cm_fail)
    assert client.healthcheck() is False


def test_prompts_entrevista_perfil_y_compatibilidad() -> None:
    assert "apertura" in FASES_VALIDAS
    prompt_preg = build_entrevista_pregunta_prompt(
        fase="apertura",
        modalidad="lectura_facil",
        contexto_ficha={"atencion": 80},
        historial_resumen=["Turno 1: saludo"],
    )
    assert ENTREVISTA_PROMPT_VERSION in prompt_preg
    assert "lectura fácil" in prompt_preg
    for tema in TEMAS_PROHIBIDOS:
        assert tema in prompt_preg

    with pytest.raises(ValueError):
        build_entrevista_pregunta_prompt(
            fase="fase_invalida",
            modalidad="estandar",
            contexto_ficha={},
            historial_resumen=[],
        )

    prompt_res = build_entrevista_resumen_prompt(
        pregunta="¿Qué tareas realiza?",
        respuesta="Organizo carpetas.",
    )
    assert ENTREVISTA_PROMPT_VERSION in prompt_res
    assert "Organizo carpetas." in prompt_res
    assert '"resumen"' in prompt_res

    prompt_perfil = build_perfil_borrador_prompt(
        dimensiones_con_trazabilidad={"atencion": {"valor": 80, "fuente": "ficha_cif"}},
        factores_entorno=[{"nombre": "iluminacion", "tipo": "facilitador"}],
        intereses=[{"area": "administracion"}],
    )
    assert PERFIL_PROMPT_VERSION in prompt_perfil
    assert "ficha_cif" in prompt_perfil

    datos_con_protegidas = {
        "atencion": 80,
        "edad": 30,
        "sexo": "F",
        "tipo_discapacidad": "visual",
        "etnia": "mestizo",
    }
    limpio = sanitize_protected_variables(datos_con_protegidas)
    assert limpio == {"atencion": 80}
    for var in VARIABLES_PROTEGIDAS:
        assert var not in limpio

    prompt_comp = build_compatibilidad_explicacion_prompt(
        puesto_nombre="Auxiliar administrativo",
        puntaje=85,
        desglose=datos_con_protegidas,
        brechas=[{"dimension": "comunicacion", "brecha": 10}],
        ajustes_sugeridos=[{"descripcion": "Lectura fácil"}],
    )
    assert COMPATIBILIDAD_PROMPT_VERSION in prompt_comp
    assert "Auxiliar administrativo" in prompt_comp
    assert "85/100" in prompt_comp
    assert "30" not in prompt_comp


def test_ollama_client_timeout_desde_env(monkeypatch) -> None:
    monkeypatch.setenv("OLLAMA_TIMEOUT_SEC", "1.2")
    client_env = OllamaClient(base_url="http://localhost:11434")
    assert client_env.timeout_sec == 1.2

    client_override = OllamaClient(base_url="http://localhost:11434", timeout_sec=5.0)
    assert client_override.timeout_sec == 5.0

    monkeypatch.setenv("OLLAMA_TIMEOUT_SEC", "invalido")
    client_fallback = OllamaClient(base_url="http://localhost:11434")
    assert client_fallback.timeout_sec == 3.0
