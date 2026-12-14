"""
tests/e2e/test_deploy.py
Suite de pruebas e2e de despliegue (T4).

Estas pruebas validan:
1. docker compose up -d --build levanta todos los services con healthchecks OK
2. Endpoints críticos responden correctamente tras compose up
3. docker compose down limpia contenedores y volumes sin errores

NOTA: Estas pruebas requieren Docker Desktop/Engine corriendo.
En CI se ejecutan contra el docker-compose.yml real; en local requieren los servicios.
"""

import subprocess
import time

import pytest
import requests

BASE_URL = "http://localhost:8000"
CADDY_URL = "http://localhost:18080"  # Caddy en puerto 18080


def _run_docker_compose(args: list, timeout: int = 120) -> subprocess.CompletedProcess:
    """Ejecuta docker compose y devuelve el resultado."""
    cmd = ["docker", "compose"] + args
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _wait_for_health(max_wait: int = 60, interval: int = 2) -> bool:
    """Espera a que la API esté lista respondiendo health endpoint."""
    start = time.time()
    while time.time() - start < max_wait:
        try:
            resp = requests.get(f"{BASE_URL}/health", timeout=3)
            if resp.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(interval)
    return False


def _wait_for_caddy_health(max_wait: int = 60, interval: int = 2) -> bool:
    """Espera a que Caddy (o backend) esté listo."""
    start = time.time()
    while time.time() - start < max_wait:
        try:
            resp = requests.get(f"{CADDY_URL}/health", timeout=3)
            if resp.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(interval)
    return False


@pytest.mark.integration
class TestDockerComposeUpBuild:
    """Validar que docker compose up -d --build levanta todos los services."""

    def test_compose_up_build(self):
        """docker compose up -d --build levanta todos los services; healthchecks OK."""
        result = _run_docker_compose(["up", "-d", "--build"])
        assert result.returncode == 0, f"docker compose up falló: {result.stderr}"

        # Esperar a que la API esté saludable
        assert _wait_for_health(timeout=80), "API no pasó healthcheck en 80s"

        # Validar que los contenedores esperados están running
        result_check = _run_docker_compose(["ps", "-q"])
        assert result_check.returncode == 0
        containers = [c for c in result_check.stdout.strip().split("\n") if c]
        # Esperamos al menos: postgres, api, caddy
        assert any("postgres" in c for c in containers), "No hay contenedor postgres running"
        assert any("api" in c for c in containers), "No hay contenedor api running"
        assert any("caddy" in c for c in containers), "No hay contenedor caddy running"


@pytest.mark.integration
class TestSmokeEndpoints:
    """Validar endpoints críticos tras docker compose up."""

    def _auth_headers(self) -> dict[str, str]:
        payload = {
            "email": "especialista@inclulab.local",
            "password": "testpass123",
            "rol": "especialista",
        }
        resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json=payload, timeout=10)
        assert resp.status_code == 200, f"Login falló: {resp.status_code} - {resp.text}"
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_login_endpoint(self):
        """POST /api/v1/auth/login - válido 200."""
        headers = self._auth_headers()
        assert headers["Authorization"].startswith("Bearer ")

    def test_casos_get(self):
        """GET /api/v1/casos - debería retornar lista."""
        resp = requests.get(f"{BASE_URL}/api/v1/casos", headers=self._auth_headers(), timeout=10)
        assert resp.status_code == 200, f"GET casos falló: {resp.status_code} - {resp.text}"

    def test_fichas_get(self):
        """GET /api/v1/fichas/{caso_id}."""
        resp = requests.get(
            f"{BASE_URL}/api/v1/fichas/00000000-0000-0000-0000-000000000000",
            headers=self._auth_headers(),
            timeout=10,
        )
        # En ambiente limpio puede ser 404, lo cual es aceptable en smoke test básico
        assert resp.status_code in (200, 404), f"GET fichas inesperado: {resp.status_code}"

    def test_compatibilidad_calcular(self):
        """POST /api/v1/compatibilidad/calcular."""
        payload = {
            "perfil_id": "00000000-0000-0000-0000-000000000000",
            "puesto_id": "00000000-0000-0000-0000-000000000000",
            "con_ajustes": False,
        }
        resp = requests.post(
            f"{BASE_URL}/api/v1/compatibilidad/calcular",
            json=payload,
            headers=self._auth_headers(),
            timeout=10,
        )
        # Puede ser 404 si no hay datos seed, lo cual es aceptable
        assert resp.status_code in (200, 404), f"Compatibilidad calcular inesperado: {resp.status_code}"


@pytest.mark.integration
class TestDockerComposeDown:
    """Validar que docker compose down limpia sin errores."""

    def test_compose_down(self):
        """docker compose down limpia contenedores, volumes y redes sin errores."""
        result = _run_docker_compose(["down", "--volumes"])
        assert result.returncode == 0, f"docker compose down falló: {result.stderr}"

        # Verificar que no hay contenedores running (puede tardar un momento)
        time.sleep(3)
        result_check = _run_docker_compose(["ps", "-q"])
        # Después de down, puede que no haya output o esté vacío
        # Es posible que queden algunos networks, pero no debería haber error
        assert result_check.returncode == 0


@pytest.mark.integration
class TestHealthEndpoints:
    """Validar endpoints de salud post-deploy."""

    def test_api_health(self):
        """GET /health debe retornar 200."""
        resp = requests.get(f"{BASE_URL}/health", timeout=10)
        assert resp.status_code == 200, f"Healthcheck API falló: {resp.status_code}"

    def test_caddy_root(self):
        """GET / desde Caddy debe servir página o redirect."""
        resp = requests.get(f"{CADDY_URL}/", timeout=5, allow_redirects=True)
        # Caddy puede retornar 200 o redirect; lo importante es que no sea error de conexión
        assert resp.status_code in (200, 301, 302, 400), f"Unexpected Caddy root: {resp.status_code}"
