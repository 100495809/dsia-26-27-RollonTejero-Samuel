import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlparse

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = PROJECT_ROOT / "model-artifact.json"
DEFAULT_DESTINATION = PROJECT_ROOT / "models" / "house_pricing_model.joblib"
CHUNK_SIZE = 1024 * 1024


def load_manifest(manifest_path: Path) -> dict:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"No se encuentra el manifiesto: {manifest_path}") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"El manifiesto no contiene JSON valido: {manifest_path}") from error

    required_fields = ("download_url", "filename", "sha256", "size_bytes")
    if not isinstance(manifest, dict) or any(
        field not in manifest for field in required_fields
    ):
        raise ValueError("El manifiesto no contiene los campos obligatorios")

    if not isinstance(manifest["filename"], str) or Path(manifest["filename"]).name != manifest["filename"]:
        raise ValueError("El nombre de archivo del manifiesto no es valido")
    if not isinstance(manifest["download_url"], str):
        raise ValueError("La URL del modelo no es valida")

    parsed_url = urlparse(manifest["download_url"])
    if parsed_url.scheme != "https" or parsed_url.hostname != "github.com":
        raise ValueError("La URL del modelo debe usar HTTPS y pertenecer a github.com")

    if not isinstance(manifest["sha256"], str) or not re.fullmatch(
        r"[0-9a-fA-F]{64}", manifest["sha256"]
    ):
        raise ValueError("El SHA-256 del manifiesto no es valido")
    if not isinstance(manifest["size_bytes"], int) or manifest["size_bytes"] <= 0:
        raise ValueError("El tamaño del modelo indicado en el manifiesto no es valido")

    return manifest


def download_model(
    manifest_path: Path = DEFAULT_MANIFEST,
    destination: Path = DEFAULT_DESTINATION,
) -> Path:
    manifest = load_manifest(manifest_path)
    if destination.name != manifest["filename"]:
        raise ValueError("El destino debe usar el nombre de archivo del manifiesto")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporal_path = None

    try:
        with requests.get(
            manifest["download_url"],
            stream=True,
            timeout=(10, 120),
        ) as response:
            response.raise_for_status()
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=destination.parent,
                prefix=f".{destination.name}.",
                suffix=".tmp",
                delete=False,
            ) as archivo:
                temporal_path = Path(archivo.name)
                digest = hashlib.sha256()
                size_bytes = 0

                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:
                        archivo.write(chunk)
                        digest.update(chunk)
                        size_bytes += len(chunk)

        if size_bytes != manifest["size_bytes"]:
            raise ValueError(
                f"El tamaño descargado no coincide: esperado {manifest['size_bytes']}, "
                f"recibido {size_bytes}"
            )
        if digest.hexdigest() != manifest["sha256"].lower():
            raise ValueError("El SHA-256 del modelo descargado no coincide")

        os.replace(temporal_path, destination)
        temporal_path = None
        return destination
    finally:
        if temporal_path is not None:
            temporal_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Descarga y verifica el artefacto del modelo"
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Ruta al manifiesto del modelo",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_DESTINATION,
        help="Ruta donde se guardara el modelo verificado",
    )
    args = parser.parse_args()

    try:
        destino = download_model(args.manifest, args.output)
    except (OSError, requests.RequestException, ValueError) as error:
        print(f"Error al descargar el modelo: {error}", file=sys.stderr)
        return 1

    print(f"Modelo verificado y guardado en: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
