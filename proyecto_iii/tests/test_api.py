from fastapi.testclient import TestClient

from src.clients.ai_client import AIClientError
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


def test_predict_returns_price_from_loaded_model(mocker):
    predictor = mocker.Mock()
    predictor.predict_price.return_value = 420000.5
    mocker.patch("src.api.main.HousePricePredictor", return_value=predictor)
    datos = {
        "area": 85,
        "rooms": 2,
        "baths": 1,
        "has_lift": True,
        "district": "Centro",
    }

    with TestClient(app) as client:
        response = client.post("/predict", json=datos)

    assert response.status_code == 200
    assert response.json() == {
        "predicted_price": 420000.5,
        "currency": "EUR",
    }
    predictor.predict_price.assert_called_once_with(
        {
            "CONSTRUCTEDAREA": 85,
            "ROOMNUMBER": 2,
            "BATHNUMBER": 1,
            "HASLIFT": 1,
            "district": "Centro",
        }
    )


def test_predict_rejects_invalid_input(mocker):
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())

    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "area": 10,
                "rooms": -1,
                "baths": 0,
                "has_lift": 2,
                "district": " ",
            },
        )

    assert response.status_code == 422


def test_predict_reports_missing_model(mocker):
    mocker.patch(
        "src.api.main.HousePricePredictor",
        side_effect=FileNotFoundError("No se encontro el modelo"),
    )

    with TestClient(app) as client:
        response = client.post(
            "/predict",
            json={
                "area": 85,
                "rooms": 2,
                "baths": 1,
                "has_lift": True,
                "district": "Centro",
            },
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "El modelo no esta cargado"


def test_evaluate_returns_full_valuation_with_mock_services(mocker, tmp_path):
    predictor = mocker.Mock()
    predictor.predict_price.return_value = 420000.5
    mocker.patch("src.api.main.HousePricePredictor", return_value=predictor)
    mocker.patch("config.settings.settings.LLM_MOCK", True)
    mocker.patch("config.settings.settings.NOMINATIM_MOCK", True)
    mocker.patch("config.settings.settings.GEO_CACHE_PATH", tmp_path / "geo_cache.json")
    datos = {
        "area": 85,
        "rooms": 2,
        "baths": 1,
        "has_lift": True,
        "latitude": 40.4224,
        "longitude": -3.7107,
    }

    with TestClient(app) as client:
        response = client.post("/evaluate", json=datos)

    assert response.status_code == 200
    resultado = response.json()
    assert resultado["predicted_price"] == 420000.5
    assert resultado["currency"] == "EUR"
    assert resultado["location"]["district"] == "Centro"
    assert resultado["location"]["neighborhood"] == "Sol"
    assert "[mock]" in resultado["valuation_report"]
    assert resultado["ai_provider"] == "mock"
    assert resultado["ai_model"] is None
    predictor.predict_price.assert_called_once_with(
        {
            "CONSTRUCTEDAREA": 85,
            "ROOMNUMBER": 2,
            "BATHNUMBER": 1,
            "HASLIFT": 1,
            "LATITUDE": 40.4224,
            "LONGITUDE": -3.7107,
            "district": "Centro",
        }
    )


def test_evaluate_rejects_incomplete_or_ambiguous_location(mocker):
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())
    base = {
        "area": 85,
        "rooms": 2,
        "baths": 1,
        "has_lift": True,
    }

    with TestClient(app) as client:
        incomplete = client.post(
            "/evaluate",
            json={**base, "latitude": 40.4224},
        )
        ambiguous = client.post(
            "/evaluate",
            json={
                **base,
                "district": "Centro",
                "latitude": 40.4224,
                "longitude": -3.7107,
            },
        )

    assert incomplete.status_code == 422
    assert ambiguous.status_code == 422


def test_evaluate_reports_missing_model(mocker):
    mocker.patch(
        "src.api.main.HousePricePredictor",
        side_effect=FileNotFoundError("No se encontro el modelo"),
    )

    with TestClient(app) as client:
        response = client.post(
            "/evaluate",
            json={
                "area": 85,
                "rooms": 2,
                "baths": 1,
                "has_lift": True,
                "district": "Centro",
            },
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "El modelo no esta cargado"


def test_evaluate_reports_ai_provider_error(mocker):
    pipeline = mocker.Mock()
    pipeline.evaluate_property.side_effect = AIClientError("Clave NVIDIA ausente")
    mocker.patch("src.api.main.HousePricePredictor", return_value=mocker.Mock())
    mocker.patch("src.api.main.ValuationPipeline", return_value=pipeline)

    with TestClient(app) as client:
        response = client.post(
            "/evaluate",
            json={
                "area": 85,
                "rooms": 2,
                "baths": 1,
                "has_lift": True,
                "district": "Centro",
            },
        )

    assert response.status_code == 502
    assert "Clave NVIDIA ausente" in response.json()["detail"]
