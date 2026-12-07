import hashlib
import json
from pathlib import Path

import pytest

from scripts.download_model import download_model, load_manifest


def crear_manifiesto(tmp_path: Path, contenido: bytes) -> Path:
    manifest = {
        "version": "modelo-test",
        "filename": "house_pricing_model.joblib",
        "download_url": (
            "https://github.com/100495809/dsia-26-27-RollonTejero-Samuel/"
            "releases/download/modelo-test/house_pricing_model.joblib"
        ),
        "sha256": hashlib.sha256(contenido).hexdigest(),
        "size_bytes": len(contenido),
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


def test_download_model_verifica_y_guarda_el_artefacto(mocker, tmp_path):
    contenido = b"modelo de prueba"
    respuesta = mocker.MagicMock()
    respuesta.__enter__.return_value = respuesta
    respuesta.iter_content.return_value = [contenido]
    mocker.patch("scripts.download_model.requests.get", return_value=respuesta)
    manifest_path = crear_manifiesto(tmp_path, contenido)
    destino = tmp_path / "models" / "house_pricing_model.joblib"

    resultado = download_model(manifest_path, destino)

    assert resultado == destino
    assert destino.read_bytes() == contenido
    respuesta.raise_for_status.assert_called_once_with()


def test_download_model_no_sustituye_archivo_si_checksum_no_coincide(
    mocker,
    tmp_path,
):
    respuesta = mocker.MagicMock()
    respuesta.__enter__.return_value = respuesta
    respuesta.iter_content.return_value = [b"modelo alterado"]
    mocker.patch("scripts.download_model.requests.get", return_value=respuesta)
    manifest_path = crear_manifiesto(tmp_path, b"modelo esperado")
    destino = tmp_path / "models" / "house_pricing_model.joblib"
    destino.parent.mkdir()
    destino.write_bytes(b"modelo anterior")

    with pytest.raises(ValueError, match="SHA-256"):
        download_model(manifest_path, destino)

    assert destino.read_bytes() == b"modelo anterior"
    assert list(destino.parent.glob("*.tmp")) == []


def test_load_manifest_rechaza_url_no_segura(tmp_path):
    manifest_path = crear_manifiesto(tmp_path, b"modelo")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["download_url"] = "http://example.com/model.joblib"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ValueError, match="HTTPS"):
        load_manifest(manifest_path)
