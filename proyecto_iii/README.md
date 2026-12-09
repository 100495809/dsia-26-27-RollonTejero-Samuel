# Proyecto III - Desarrollo End-to-End
## Sistema de tasación inmobiliaria en Madrid

Este proyecto amplía el sistema de tasación del Proyecto II para que se pueda utilizar de principio a fin desde una aplicación web. El usuario introduce los datos de una vivienda en un dashboard; la aplicación consulta una API, calcula un precio con el modelo de Scikit-Learn y solicita a NVIDIA un informe de texto que acompaña a la estimación.

La aplicación se puede ejecutar en local con Docker o consultar en Render:

**Demo:** [https://tasador-inmuebles-proyecto-iii.onrender.com/](https://tasador-inmuebles-proyecto-iii.onrender.com/)

[![CI Proyecto III](https://github.com/100495809/dsia-26-27-RollonTejero-Samuel/actions/workflows/proyecto_iii_ci.yml/badge.svg)](https://github.com/100495809/dsia-26-27-RollonTejero-Samuel/actions/workflows/proyecto_iii_ci.yml)

---

## 1. Arquitectura y funcionamiento

El proyecto tiene dos partes. La primera prepara los datos y entrena el modelo. La segunda utiliza el modelo ya entrenado para atender las tasaciones desde la web.

```mermaid
flowchart LR
    CSV["Datos de viviendas de Madrid"] --> PRE["Limpieza y preparación"]
    OSM["OpenStreetMap / Nominatim"] --> PRE
    PRE --> TRAIN["Entrenamiento y evaluación"]
    TRAIN --> ART["Modelo y métricas"]
    ART --> API["API FastAPI"]
    USER["Usuario"] --> WEB["Dashboard Streamlit"]
    WEB -->|Peticiones HTTP| API
    API -->|Coordenadas| OSM
    API --> PRED["Predicción Scikit-Learn"]
    PRED --> REPORT["Informe de tasación"]
    NVIDIA["Servicio de NVIDIA"] --> REPORT
    PRED --> REPORT
    REPORT --> API
    API --> WEB
```

Cuando el usuario elige un distrito, ese nombre se envía directamente a la API. Si elige coordenadas, la API consulta Nominatim para obtener el distrito y el barrio. Después, el modelo calcula el precio y NVIDIA redacta un informe breve con los datos de la vivienda y la estimación.

El dashboard se comunica con FastAPI mediante peticiones HTTP. En Docker local son dos servicios separados. En Render se ejecutan dentro de un único servicio: el dashboard recibe las visitas públicas y la API permanece accesible internamente desde el mismo contenedor.

---

## 2. Datos, modelo y resultados

### 2.1. Origen y licencia de los datos

El conjunto utilizado corresponde a viviendas anunciadas en Madrid en 2018. La fuente original es el proyecto [idealista18](https://github.com/paezha/idealista18), que publica datos de viviendas de Madrid, Barcelona y Valencia. Su objeto `Madrid_Sale` contiene 94.815 anuncios y se distribuye originalmente en formato `.rda`, propio de R. En este proyecto se exportaron los registros de Madrid a CSV para que el preprocesamiento pueda cargarlos con pandas y preparar los datos que utiliza Scikit-Learn. En el repositorio de origen se indica la licencia **Open Database License (ODbL) 1.0**. También se puede consultar el artículo que describe el conjunto de datos en [Environment and Planning B](https://doi.org/10.1177/23998083241242844).

Como los datos son de 2018, los precios pueden estar desactualizados y las estimaciones no necesariamente reflejan el mercado actual. El archivo de entrada que espera el proyecto es `data/madrid.csv` y ocupa aproximadamente 22 MB. No está incluido en este repositorio; para repetir el preprocesamiento o el entrenamiento hay que obtener o preparar la exportación y guardarla con ese nombre en la carpeta `data`.

El CSV y el modelo entrenado no forman parte de la versión actual del proyecto y están excluidos por `.gitignore`.

El preprocesamiento descarta valores inválidos y consulta [Nominatim de OpenStreetMap](https://nominatim.openstreetmap.org/) para asociar coordenadas con distritos y barrios. Las coordenadas se agrupan redondeándolas a dos decimales y se guardan en una caché local para reducir consultas repetidas. Para el uso de OpenStreetMap se debe respetar su [política de uso](https://operations.osmfoundation.org/policies/nominatim/) y atribuir los datos a [OpenStreetMap](https://www.openstreetmap.org/copyright).

### 2.2. Modelo y métricas

El precio se estima con un `RandomForestRegressor` dentro de un `Pipeline` de Scikit-Learn. El modelo utiliza la superficie, el número de habitaciones y baños, las comodidades disponibles y el distrito. El barrio se muestra como información de ubicación, pero no es una variable de entrada del modelo.

Si se introduce un distrito que no aparecía durante el entrenamiento, el modelo no se detiene: el codificador ignora esa categoría y genera una predicción. Esa estimación puede ser menos fiable que una realizada para un distrito conocido.

El modelo se evaluó separando los datos en un 80 % para entrenamiento y un 20 % para prueba. También se compara con un `DummyRegressor`, que predice el precio medio del conjunto de entrenamiento:

| Métrica | Random Forest | Baseline |
|---|---:|---:|
| MAE | 79.255,24 € | 255.815,89 € |
| RMSE | 141.260,12 € | 403.171,76 € |
| R² | 0,8772 | 0,0000 |

El MAE indica que, en el conjunto de prueba, el error absoluto medio fue de unos 79.255 €. Es una medida de evaluación, no una garantía sobre el error de una vivienda concreta. El detalle se guarda en `models/metrics.json` y se puede consultar desde el dashboard.

### 2.3. Preprocesar y entrenar de nuevo

Para repetir el entrenamiento se necesita `data/madrid.csv`. Primero se prepara el CSV y después se entrena el modelo:

```powershell
cd proyecto_iii
uv run python main.py preprocess --input data/madrid.csv
uv run python main.py train --data data/madrid_limpio.csv
```

El subcomando `preprocess` consulta Nominatim para obtener la ubicación de las viviendas y guarda los datos procesados en `data/madrid_limpio.csv`. En una instalación nueva, la caché geográfica no está incluida, por lo que la consulta de ubicaciones puede tardar debido al límite de peticiones del servicio. Por eso, se recomienda respetar la [política de Nominatim](https://operations.osmfoundation.org/policies/nominatim/) y no ejecutar el proceso completo varias veces seguidas.

Para comprobar el proceso con una muestra pequeña y sin consultas reales de ubicación, se puede utilizar:

```powershell
uv run python main.py preprocess --input data/madrid.csv --sample 500 --mock-geo
uv run python main.py train --data data/madrid_mock_limpio.csv --sample 500
```

El modo simulado asigna una ubicación de ejemplo, así que sirve para probar el código, no para obtener métricas representativas. El entrenamiento guarda las métricas en `models/metrics.json` y el modelo local en `models/house_pricing_model.joblib`. Este último está excluido de Git; para sustituir el modelo de Render hay que publicar el nuevo archivo en una release y actualizar su manifiesto.

### 2.4. Descarga y verificación del modelo

El archivo `house_pricing_model.joblib` se publica en la release [`modelo-v1`](https://github.com/100495809/dsia-26-27-RollonTejero-Samuel/releases/tag/modelo-v1), y `model-artifact.json` indica su URL, tamaño y SHA-256. El script de descarga comprueba el tamaño y el hash antes de guardar el archivo, para evitar usar un modelo incompleto o distinto del publicado.

Para descargarlo manualmente desde la carpeta `proyecto_iii`:

```powershell
uv run python scripts/download_model.py
```

Docker ejecuta esa descarga durante la creación de la imagen. Si se entrena un modelo nuevo, hay que revisar sus métricas y publicar el artefacto actualizado en una release; entrenar localmente no cambia el modelo que ya está publicado en Render.

---

## 3. Instalación y configuración local

Se necesita Git, Python 3.10 o posterior y `uv`. Las instrucciones de instalación de `uv` están en su [documentación oficial](https://docs.astral.sh/uv/getting-started/installation/). Docker Compose es opcional y solo hace falta para la ejecución con contenedores.

Se utiliza `uv` para instalar las dependencias declaradas en `pyproject.toml` y fijadas en `uv.lock`; no se instala con `requirements.txt` ni hace falta activar el entorno virtual manualmente.

Si todavía no se dispone de una copia local, se puede clonar el repositorio y acceder a la carpeta del Proyecto III:

```powershell
git clone https://github.com/100495809/dsia-26-27-RollonTejero-Samuel.git
cd dsia-26-27-RollonTejero-Samuel
cd proyecto_iii
```

Desde la carpeta `proyecto_iii`, el siguiente bloque instala las dependencias, crea `.env` a partir de la plantilla y descarga el modelo:

```powershell
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uv run python scripts/download_model.py
```

`uv sync --locked` crea `.venv` y sincroniza las versiones fijadas en el archivo lock. El archivo `.env` contiene la configuración local y no se debe subir a Git. La descarga del modelo es necesaria para arrancar la API y el dashboard; no requiere el dataset.

La plantilla configura `LLM_MOCK=true`, por lo que las tasaciones utilizan un informe simulado y no consumen cuota de NVIDIA. Para realizar una llamada real, se debe configurar en `.env` la clave `NVIDIA_API_KEY` y cambiar `LLM_MOCK=false`. La clave nunca debe escribirse en el README ni añadirse a Git. En Render se guarda como variable secreta del servicio.

Para ejecutar localmente sin llamadas externas, también se debe establecer `NOMINATIM_MOCK=true` en `.env`. Si se quieren resolver coordenadas con Nominatim, se puede dejar `NOMINATIM_MOCK=false`; las solicitudes respetan una pausa mínima entre consultas.

Las variables principales de `.env` son:

| Variable | Uso |
|---|---|
| `NVIDIA_API_KEY` | Clave para solicitar a NVIDIA el informe de tasación |
| `LLM_MOCK` | `true` usa un informe simulado; `false` usa el servicio de NVIDIA |
| `LLM_BASE_URL` | Dirección del servicio de NVIDIA |
| `LLM_MODEL_ID` | Identificador del modelo de NVIDIA |
| `NOMINATIM_MOCK` | `true` simula la ubicación; `false` consulta OpenStreetMap |
| `API_URL` | Dirección de FastAPI que utiliza el dashboard |
| `MODEL_PATH` | Ruta local del archivo del modelo |
| `METRICS_PATH` | Ruta del archivo de métricas |

### 3.1. Arrancar la API y el dashboard sin Docker

Desde la carpeta `proyecto_iii`, se deben abrir dos terminales. Antes, es necesario completar la instalación, crear `.env` y descargar el modelo siguiendo la sección 3.

En una terminal se inicia FastAPI:

```powershell
uv run uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

En la otra terminal se inicia el dashboard:

```powershell
uv run streamlit run dashboard/app.py
```

El dashboard estará en [http://localhost:8501](http://localhost:8501). La documentación interactiva de la API estará en [http://localhost:8000/docs](http://localhost:8000/docs).

---

## 4. API y dashboard

La API valida los datos de entrada y ofrece estos endpoints:

| Método y ruta | Función |
|---|---|
| `GET /health` | Indica si la API está disponible, cuánto tarda en responder y si el modelo está cargado |
| `GET /metrics` | Devuelve las métricas guardadas del modelo |
| `POST /predict` | Devuelve solo la predicción numérica |
| `POST /evaluate` | Resuelve la ubicación cuando se reciben coordenadas, predice el precio y genera el informe |

Para `/evaluate` se debe indicar un distrito o un par de coordenadas, pero no ambos. Las superficies aceptadas van de 15 a 800 m²; también se comprueban habitaciones, baños y los límites geográficos de las coordenadas. Las entradas que no cumplen el esquema se rechazan con el código HTTP 422.

El dashboard tiene dos pestañas:

* **Tasación** permite introducir superficie, habitaciones, baños, ascensor y ubicación. Muestra el precio estimado, la ubicación obtenida, el informe generado y, cuando se usa el servicio remoto, el modelo que lo redactó.
* **Operación** consulta `/health` y `/metrics` para mostrar el estado de la API, la latencia y las métricas del modelo.

En Render la API no está publicada como una URL independiente. La pestaña de operación la consulta desde el dashboard a través de la conexión interna del servicio.

---

## 5. Ejecución con Docker Compose

Docker Compose permite ejecutar en local la API y el dashboard como dos contenedores conectados entre sí. Desde la carpeta `proyecto_iii`, debe estar creado y configurado `.env` como se explica en la sección 3. Después, se pueden iniciar los servicios:

```powershell
docker compose up --build -d
```

La primera construcción descarga las dependencias, descarga y verifica el modelo, y crea las imágenes. Después se puede abrir:

* Dashboard: [http://localhost:8501](http://localhost:8501)
* Documentación de la API: [http://localhost:8000/docs](http://localhost:8000/docs)

Para ejecutar sin servicios externos, `.env` debe tener `LLM_MOCK=true` y `NOMINATIM_MOCK=true` antes de iniciar Compose.

Comandos útiles para trabajar:

```powershell
# Ver el estado de los servicios
docker compose ps

# Seguir los registros de API y dashboard
docker compose logs -f

# Parar los contenedores sin eliminarlos
docker compose stop

# Volver a arrancar los contenedores parados
docker compose start

# Parar y eliminar los contenedores y la red de este proyecto
docker compose down
```

Al cambiar el código, se debe ejecutar `docker compose up --build -d` para que Docker vuelva a construir la imagen y aplique los cambios. Como el Dockerfile actual descarga el modelo durante la construcción, una reconstrucción puede volver a descargarlo si se invalida esa capa. Si solo cambian valores de `.env`, no hace falta reconstruir las imágenes; basta con recrear el servicio API para aplicar la configuración:

```powershell
docker compose up -d --force-recreate api
```

`docker compose down` solo elimina los contenedores y la red de este proyecto Compose; no elimina los de otros proyectos ni las imágenes. Por eso se pueden volver a crear sin reconstruirlas con `docker compose up -d`. No uses `docker compose down --rmi all` salvo que también quieras borrar las imágenes y aceptar que habrá que construirlas y descargar el modelo otra vez.

---

## 6. Pruebas y ejecución automática

Las pruebas comprueban la validación de la API, la predicción, el dashboard, la descarga verificada del modelo, el preprocesamiento y el flujo completo. Las llamadas a NVIDIA y Nominatim se simulan para que la suite no dependa de sus servicios ni consuma cuota.

Para ejecutar las pruebas desde `proyecto_iii`, es necesario tener el modelo descargado. Después se ejecuta:

```powershell
uv run pytest
```

Para ver también el porcentaje de cobertura:

```powershell
uv run pytest --cov=src --cov=dashboard --cov=main --cov-report=term-missing
```

GitHub Actions ejecuta estas pruebas en cada cambio a `main` y en las solicitudes de integración. El workflow instala las dependencias con `uv sync --locked`, descarga el modelo y ejecuta la suite con los servicios externos simulados.

La declaración de uso de IA, incluyendo proveedor, tarea y modelo, está en [AI_USAGE.md](AI_USAGE.md).

---

## 7. Despliegue en Render

La aplicación se publica como un único servicio Docker. Para configurarlo se utiliza el repositorio público de GitHub y estos valores:

* **Root Directory:** `proyecto_iii`
* **Build Command:** vacío; Render construye la imagen con el `Dockerfile`
* **Start Command:** vacío; el `Dockerfile` arranca `scripts/start_render.py`
* **Variables de entorno:** `LLM_MOCK=false` y `NVIDIA_API_KEY` como variable secreta. `NOMINATIM_MOCK=false` permite resolver las coordenadas reales con OpenStreetMap.

El proceso de arranque inicia FastAPI en una dirección interna y abre Streamlit en el puerto asignado por Render. Así el dashboard es la parte pública y se comunica con la API sin necesitar un segundo servicio.

Como el servicio se creó desde la opción **Public Git Repository**, los cambios no se despliegan automáticamente. Después de subir el commit a GitHub, se debe abrir el servicio en Render, acceder a **Deploys** y seleccionar **Manual Deploy → Deploy latest commit**. La dirección pública del proyecto es [tasador-inmuebles-proyecto-iii.onrender.com](https://tasador-inmuebles-proyecto-iii.onrender.com/).


