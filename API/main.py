from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from modelo import analisar_codigo

app = FastAPI(title="API de Análise de Código")

# --------------------------------------------------------------
# CORS: libera o front React (ajuste as origens para produção)
# --------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3002",
        "http://localhost:5173",  # Vite
    ],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


# --------------------------------------------------------------
# Schemas (contrato combinado com o front)
# --------------------------------------------------------------
class RequisicaoAnalise(BaseModel):
    CODIGO: str


class RespostaAnalise(BaseModel):
    ERRO: str
    LINHA: int | None = None


# --------------------------------------------------------------
# Rota
# --------------------------------------------------------------
@app.post("/analisar", response_model=RespostaAnalise)
def analisar(requisicao: RequisicaoAnalise):
    if not requisicao.CODIGO.strip():
        raise HTTPException(status_code=400, detail="Campo CODIGO vazio.")

    resultado = analisar_codigo(requisicao.CODIGO)
    return RespostaAnalise(ERRO=resultado["ERRO"], LINHA=resultado["LINHA"])


@app.get("/health")
def health():
    return {"status": "ok"}
