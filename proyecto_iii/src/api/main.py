from contextlib import asynccontextmanager
import json
from time import perf_counter

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from config.settings import settings
from src.clients.ai_client import AIClientError
from src.models.predictor import HousePricePredictor
from src.pipeline import ValuationPipeline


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


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    area: float = Field(ge=15, le=800, allow_inf_nan=False)
    rooms: int = Field(ge=0)
    baths: int = Field(ge=1)
    has_lift: bool
    district: str = Field(min_length=1, max_length=80)


class PredictionResponse(BaseModel):
    predicted_price: float
    currency: str = "EUR"


class EvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    area: float = Field(ge=15, le=800, allow_inf_nan=False)
    rooms: int = Field(ge=0)
    baths: int = Field(ge=1)
    has_lift: bool
    district: str | None = Field(default=None, min_length=1, max_length=80)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)

    @model_validator(mode="after")
    def validar_ubicacion(self) -> "EvaluationRequest":
        tiene_latitud = self.latitude is not None
        tiene_longitud = self.longitude is not None

        if tiene_latitud != tiene_longitud:
            raise ValueError("Se deben indicar latitud y longitud conjuntamente")
        if tiene_latitud == (self.district is not None):
            raise ValueError("Indique un distrito o un par de coordenadas, no ambos")

        return self


class EvaluationResponse(BaseModel):
    property: dict[str, object]
    location: dict[str, str]
    predicted_price: float
    currency: str = "EUR"
    valuation_report: str
    ai_provider: str
    ai_model: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.predictor = None
    app.state.pipeline = None
    app.state.model_error = None

    try:
        app.state.predictor = HousePricePredictor()
        app.state.pipeline = ValuationPipeline(predictor=app.state.predictor)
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


@app.post("/predict", response_model=PredictionResponse)
def predict(data: PredictionRequest, request: Request) -> PredictionResponse:
    predictor = request.app.state.predictor
    if predictor is None:
        raise HTTPException(status_code=503, detail="El modelo no esta cargado")

    property_data = {
        "CONSTRUCTEDAREA": data.area,
        "ROOMNUMBER": data.rooms,
        "BATHNUMBER": data.baths,
        "HASLIFT": int(data.has_lift),
        "district": data.district,
    }
    predicted_price = predictor.predict_price(property_data)

    return PredictionResponse(predicted_price=predicted_price)


@app.post("/evaluate", response_model=EvaluationResponse)
def evaluate(data: EvaluationRequest, request: Request) -> EvaluationResponse:
    pipeline = request.app.state.pipeline
    if pipeline is None:
        raise HTTPException(status_code=503, detail="El modelo no esta cargado")

    property_data = {
        "CONSTRUCTEDAREA": data.area,
        "ROOMNUMBER": data.rooms,
        "BATHNUMBER": data.baths,
        "HASLIFT": int(data.has_lift),
    }
    if data.district is not None:
        property_data["district"] = data.district
    else:
        property_data["LATITUDE"] = data.latitude
        property_data["LONGITUDE"] = data.longitude

    try:
        result = pipeline.evaluate_property(property_data)
    except AIClientError as error:
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo generar el informe de tasacion: {error}",
        ) from error

    return EvaluationResponse(**result)
