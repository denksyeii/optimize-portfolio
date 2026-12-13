import io
import numpy as np
import pandas as pd
from scipy.optimize import minimize

TRADING_DAYS = 252


def load_returns_csv(file_bytes: bytes) -> pd.DataFrame:
    """Lee el CSV de retornos diarios y extrae solo las columnas numéricas (tickers)."""
    df = pd.read_csv(io.BytesIO(file_bytes))

    # selecciona únicamente columnas numéricas (descarta la columna de fechas/texto)
    numeric_df = df.select_dtypes(include=[np.number])

    # si existe una columna índice sin nombre (ej. 'Unnamed: 0'), la descartamos
    numeric_df = numeric_df.loc[:, ~numeric_df.columns.str.startswith("Unnamed:")]

    # slimina filas con valores faltantes para no romper la covarianza
    numeric_df = numeric_df.dropna()

    if numeric_df.empty or numeric_df.shape[1] < 1:
        raise ValueError("El CSV no contiene datos numéricos válidos de retornos.")

    if len(numeric_df) < 2:
        raise ValueError("Se necesitan al menos 2 días de retornos para estimar riesgo.")

    return numeric_df


def optimize_portfolio(
    returns_df: pd.DataFrame,
    risk_level: float,
    max_weight: float,
) -> dict[str, float]:
    """
    Optimiza un portafolio bajo Markowitz (Media-Varianza):
    Maximiza retorno esperado anualizado sujeto a volatilidad <= risk_level
    y pesos en [0, max_weight] que sumen 1.
    """
    tickers = list(returns_df.columns)
    n_assets = len(tickers)

    # validaciones matemáticas básicas (factibilidad)
    if risk_level <= 0:
        raise ValueError("risk_level debe ser mayor que 0.")
    if max_weight <= 0 or max_weight > 1:
        raise ValueError("max_weight debe estar en el rango (0, 1].")
    if n_assets * max_weight < 1.0 - 1e-9:
        raise ValueError(
            f"Imposible invertir el 100%: con {n_assets} activos y "
            f"max_weight={max_weight}, la suma máxima posible es {n_assets * max_weight:.4f}."
        )

    # 1. estadísticas anualizadas
    mu = returns_df.mean().to_numpy(dtype=float) * TRADING_DAYS
    cov = returns_df.cov().to_numpy(dtype=float) * TRADING_DAYS

    # 2. función objetivo: minimizar el retorno negativo (= maximizar retorno)
    def neg_expected_return(weights: np.ndarray) -> float:
        return -float(weights @ mu)

    # 3. restricciones (en SciPy, 'ineq' exige expresión >= 0)
    constraints = [
        # Suma de pesos == 1
        {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        # Varianza del portafolio <= risk_level^2
        {"type": "ineq", "fun": lambda w: (risk_level ** 2) - float(w @ cov @ w)},
    ]

    # 4. cotas individuales por activo: 0 <= w_i <= max_weight
    bounds = [(0.0, max_weight) for _ in range(n_assets)]

    # 5. punto de partida inicial: portafolio equiponderado (1/N)
    initial_weights = np.full(n_assets, 1.0 / n_assets)

    result = minimize(
        fun=neg_expected_return,
        x0=initial_weights,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"ftol": 1e-10, "maxiter": 1000},
    )

    if not result.success:
        # si falla, calculamos la mínima volatilidad alcanzable para dar un error útil
        min_vol_res = minimize(
            fun=lambda w: float(w @ cov @ w),
            x0=initial_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=[{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}],
        )
        if min_vol_res.success:
            min_vol = float(np.sqrt(max(min_vol_res.fun, 0.0)))
            if risk_level < min_vol:
                raise ValueError(
                    f"El risk_level={risk_level} es inalcanzable con estas restricciones. "
                    f"La volatilidad mínima posible para este universo es {min_vol:.4f}."
                )
        raise ValueError(f"No se pudo converger a una solución óptima: {result.message}")

    # limpieza de ruido numérico (ej. -1e-17 -> 0.0)
    weights = np.clip(result.x, 0.0, max_weight)
    weights[weights < 1e-6] = 0.0

    return {ticker: round(float(w), 6) for ticker, w in zip(tickers, weights)}