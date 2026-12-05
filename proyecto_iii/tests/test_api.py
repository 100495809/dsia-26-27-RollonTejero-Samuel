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
