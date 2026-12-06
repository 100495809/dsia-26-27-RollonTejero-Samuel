import os
from urllib.parse import urljoin

import requests


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def solicitar_api(
    metodo: str,
    ruta: str,
    api_url: str = API_URL,
    timeout: float = 30,
    payload: dict | None = None,
) -> requests.Response:
    url = urljoin(f"{api_url.rstrip('/')}/", ruta.lstrip("/"))
    return requests.request(
        metodo,
        url,
        json=payload,
        timeout=timeout,
    )
