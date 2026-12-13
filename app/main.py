from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from app.optimizer import load_returns_csv, optimize_portfolio

app = FastAPI(
    title="Portfolio Optimization API",
    description="Servicio REST para optimización de portafolios usando Media-Varianza (Markowitz).",
    version="1.0.0",
)

@app.get("/")
def root():
    return {
        "message": "Portfolio Optimization API",
        "docs": "/docs",
        "endpoint": "POST /optimize-portfolio",
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/optimize-portfolio")
async def optimize_portfolio_endpoint(
    file: UploadFile = File(...),
    risk_level: float = Form(...),
    max_weight: float = Form(...),
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="El archivo debe estar en formato CSV.")

    try:
        contents = await file.read()
        returns_df = load_returns_csv(contents)
        optimal_weights = optimize_portfolio(
            returns_df=returns_df,
            risk_level=risk_level,
            max_weight=max_weight,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Error procesando la solicitud: {exc}")

    return {"optimal_portfolio": optimal_weights}