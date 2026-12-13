# Servicio de Optimización de Portafolios

API REST desarrollada en Python con **FastAPI** y **SciPy** para estimar portafolios óptimos a partir de retornos diarios en formato CSV.

## Servicio desplegado

- **URL base:** https://markowitz-api.onrender.com
- **Endpoint principal:** `POST https://markowitz-api.onrender.com/optimize-portfolio`
- **Documentación interactiva (Swagger):** https://markowitz-api.onrender.com/docs
- **Health check:** https://markowitz-api.onrender.com/health

> **Nota:** El servicio está alojado en el plan gratuito de Render. Si lleva más de 15 minutos sin recibir tráfico, la primera solicitud puede demorar entre 30 y 50 segundos mientras el servidor se activa; las solicitudes posteriores responden de inmediato.

## Modelo de optimización elegido y por qué

Se implementó el modelo **Media-Varianza de Markowitz**, resuelto mediante programación cuadrática secuencial (**SLSQP** en `scipy.optimize`):

- **Métrica de riesgo (`risk_level`):** Volatilidad anualizada del portafolio ($\sigma_p = \sqrt{w^T \Sigma w}$), anualizando los retornos y la matriz de covarianza diarios asumiendo 252 días bursátiles.
- **Criterio de optimalidad:** Maximizar el retorno esperado anualizado ($w^T \mu$) sujeto a:
  - Límite de riesgo: $\sigma_p \le \text{risk\_level}$ (implementado como $w^T \Sigma w \le \text{risk\_level}^2$ para mayor estabilidad numérica).
  - Inversión total: $\sum_{i=1}^{n} w_i = 1$.
  - Restricciones de concentración *long-only*: $0 \le w_i \le \text{max\_weight}$.
- **Justificación de la elección:** Markowitz formula un problema de optimización convexo que garantiza soluciones reproducibles e interpretables, captura explícitamente la diversificación entre activos mediante la matriz de covarianza, no depende de parámetros subjetivos externos (como vistas de mercado en Black-Litterman) y permite imponer de manera exacta tanto el tope de riesgo como el peso máximo por activo.

## Uso de la API

### Parámetros (`multipart/form-data`)

- `file`: Archivo CSV con retornos diarios por activo (el encabezado corresponde a los tickers).
- `risk_level` (`float`): Volatilidad anualizada máxima permitida.
- `max_weight` (`float`): Peso máximo permitido por activo (en el rango `(0, 1]`).

### Ejemplo con `curl`

```bash
curl -X POST [https://markowitz-api.onrender.com/optimize-portfolio](https://markowitz-api.onrender.com/optimize-portfolio) \
  -F "file=@returns.csv" \
  -F "risk_level=1.0" \
  -F "max_weight=0.15"
```

### Ejemplo de respuesta (`200 OK`)

```json
{
  "optimal_portfolio": {
    "SPY US Equity": 0.1,
    "FTEC US Equity": 0.15,
    "KOMP US Equity": 0.0,
    "QQQM US Equity": 0.15
  }
}
```

## Estructura del proyecto

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py          # Endpoints FastAPI y validaciones HTTP
│   └── optimizer.py     # Lectura de CSV y optimización de Markowitz
├── requirements.txt     # Dependencias del proyecto
└── README.md
```

## Ejecución local

```bash
python -m venv venv
# En Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# En Linux / macOS:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

La API quedará disponible en `http://127.0.0.1:8000` y su documentación en `http://127.0.0.1:8000/docs`.