from contextlib import asynccontextmanager
import json
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ValidationError

from config.settings import settings
from src.models.predictor import HousePricePredictor


class MetricsResponse(BaseModel):
    mae: float
    rmse: float
    r2_score: float


class HealthResponse(BaseModel):
    status: str
    version: str
    latency_ms: float
    model_loaded: bool
    model_error: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.predictor = None
    app.state.model_error = None

    try:
        app.state.predictor = HousePricePredictor()
    except FileNotFoundError as error:
        app.state.model_error = str(error)

    yield


app = FastAPI(
    title="API de tasacion inmobiliaria de Madrid",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health(request: Request, response: Response) -> HealthResponse:
    inicio = perf_counter()
    predictor = request.app.state.predictor
    modelo_cargado = predictor is not None

    if not modelo_cargado:
        response.status_code = 503

    return HealthResponse(
        status="ok" if modelo_cargado else "degraded",
        version=request.app.version,
        latency_ms=round((perf_counter() - inicio) * 1000, 3),
        model_loaded=modelo_cargado,
        model_error=request.app.state.model_error,
    )


@app.get("/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    metrics_path = settings.get_absolute_path(settings.METRICS_PATH)

    try:
        metrics_data = json.loads(metrics_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="No se encuentra el archivo de metricas",
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HTTPException(
            status_code=500,
            detail="El archivo de metricas no contiene JSON valido",
        ) from error

    try:
        return MetricsResponse.model_validate(metrics_data)
    except ValidationError as error:
        raise HTTPException(
            status_code=500,
            detail="El archivo de metricas no tiene el formato esperado",
        ) from error
