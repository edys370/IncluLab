"""Aplicación principal FastAPI de INCLULAB-AI."""

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.errors import InclulabError, inclulab_error_handler

app = FastAPI(title="INCLULAB-AI API", version="0.1.0")
app.add_exception_handler(InclulabError, inclulab_error_handler)
app.include_router(api_router)


@app.get("/health")
def health():
    return {"status": "ok"}
