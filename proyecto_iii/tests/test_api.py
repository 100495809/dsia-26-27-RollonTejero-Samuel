from fastapi.testclient import TestClient

from src.api.main import app


def test_health_reports_loaded_model(mocker):
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "0.1.0"
    assert response.json()["latency_ms"] >= 0
    assert response.json()["model_loaded"] is True
    assert response.json()["model_error"] is None


def test_health_reports_missing_model(mocker):
    mocker.patch(
        "src.api.main.HousePricePredictor",
        side_effect=FileNotFoundError("No se encontro el modelo"),
    )

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["model_loaded"] is False
    assert response.json()["model_error"] == "No se encontro el modelo"


def test_metrics_returns_model_metrics(mocker, tmp_path):
    metrics_path = tmp_path / "metrics.json"
    metrics_path.write_text(
        '{"mae": 79255.24, "rmse": 141260.12, "r2_score": 0.8772}',
        encoding="utf-8",
    )
    mocker.patch("src.api.main.settings.METRICS_PATH", metrics_path)
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())

    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert response.json() == {
        "mae": 79255.24,
        "rmse": 141260.12,
        "r2_score": 0.8772,
    }


def test_metrics_reports_missing_file(mocker, tmp_path):
    mocker.patch("src.api.main.settings.METRICS_PATH", tmp_path / "missing.json")
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())

    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 503
    assert response.json()["detail"] == "No se encuentra el archivo de metricas"


def test_metrics_reports_invalid_json(mocker, tmp_path):
    metrics_path = tmp_path / "metrics.json"
    metrics_path.write_text("{", encoding="utf-8")
    mocker.patch("src.api.main.settings.METRICS_PATH", metrics_path)
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())

    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 500
    assert response.json()["detail"] == "El archivo de metricas no contiene JSON valido"
