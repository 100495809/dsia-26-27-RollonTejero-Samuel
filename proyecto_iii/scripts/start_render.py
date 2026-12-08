import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


API_HOST = "127.0.0.1"
API_PORT = int(os.getenv("API_PORT", "8000"))
STREAMLIT_PORT = int(os.getenv("PORT", "8501"))
API_STARTUP_TIMEOUT = int(os.getenv("API_STARTUP_TIMEOUT", "90"))
PROJECT_ROOT = Path(__file__).resolve().parents[1]
detener = False


def recibir_senal(_numero, _marco):
    global detener
    detener = True


def api_lista() -> bool:
    try:
        with urlopen(f"http://{API_HOST}:{API_PORT}/health", timeout=2) as response:
            estado = json.loads(response.read())
        return response.status == 200 and estado["model_loaded"]
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError):
        return False


def esperar_api(proceso_api: subprocess.Popen) -> None:
    limite = time.monotonic() + API_STARTUP_TIMEOUT
    while time.monotonic() < limite and not detener:
        if proceso_api.poll() is not None:
            raise RuntimeError("FastAPI termino antes de cargar el modelo")
        if api_lista():
            return
        time.sleep(1)

    if detener:
        return
    raise RuntimeError("FastAPI no estuvo lista dentro del tiempo esperado")


def detener_proceso(proceso: subprocess.Popen | None) -> None:
    if proceso is None or proceso.poll() is not None:
        return

    proceso.terminate()
    try:
        proceso.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait()


def ejecutar() -> int:
    os.chdir(PROJECT_ROOT)
    os.environ.setdefault("API_URL", f"http://{API_HOST}:{API_PORT}")
    signal.signal(signal.SIGTERM, recibir_senal)
    signal.signal(signal.SIGINT, recibir_senal)

    proceso_api = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.api.main:app",
            "--host",
            API_HOST,
            "--port",
            str(API_PORT),
        ]
    )
    proceso_dashboard = None

    try:
        esperar_api(proceso_api)
        if detener:
            return 0

        proceso_dashboard = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "dashboard/app.py",
                "--server.address=0.0.0.0",
                f"--server.port={STREAMLIT_PORT}",
                "--server.headless=true",
            ]
        )

        while not detener:
            if proceso_api.poll() is not None:
                raise RuntimeError("FastAPI termino mientras Streamlit estaba activo")
            if proceso_dashboard.poll() is not None:
                return proceso_dashboard.returncode
            time.sleep(1)
        return 0
    finally:
        detener_proceso(proceso_dashboard)
        detener_proceso(proceso_api)


if __name__ == "__main__":
    try:
        codigo_salida = ejecutar()
    except RuntimeError as error:
        print(f"Error al iniciar el servicio: {error}", file=sys.stderr)
        raise SystemExit(1) from error
    raise SystemExit(codigo_salida)
