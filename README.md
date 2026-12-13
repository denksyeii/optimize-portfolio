# Servicio de Optimización de Portafolios

API REST desarrollada en Python con FastAPI y SciPy para estimar portafolios óptimos a partir de retornos diarios en formato CSV.

## Modelo elegido y justificación

Se implementó el modelo **Media-Varianza de Markowitz**, resuelto mediante programación cuadrática secuencial (**SLSQP** en `scipy.optimize`):

- **Métrica de riesgo (`risk_level`):** Volatilidad anualizada del portafolio ($\sigma_p = \sqrt{w^T \Sigma w}$), anualizando retornos y covarianzas diarias con 252 días bursátiles.
- **Criterio de optimalidad:** Maximizar el retorno esperado anualizado ($w^T \mu$) sujeto a $\sigma_p \le \text{risk\_level}$, inversión total ($\sum w_i = 1$) y restricciones *long-only* de concentración ($0 \le w_i \le \text{max\_weight}$).
- **Por qué Markowitz:** Es un problema convexo con solución estable y reproducible, captura la diversificación mediante la matriz de covarianza sin requerir parámetros subjetivos externos (a diferencia de Black-Litterman) y permite incorporar restricciones exactas tanto lineales como cuadráticas.

## Estructura del proyecto

- `app/main.py`: Definición del endpoint `POST /optimize-portfolio` y validaciones HTTP.
- `app/optimizer.py`: Carga del CSV, anualización de estadísticas y optimización con SciPy.
- `requirements.txt`: Dependencias del proyecto.

## Ejecución local

```bash
python -m venv venv
pip install -r requirements.txt
uvicorn app.main:app --reload