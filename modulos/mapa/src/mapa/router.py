"""Router HTTP do módulo mapa. Endpoints de negócio chegam nas fases 2–5 (ver openapi.yaml)."""

from fastapi import APIRouter

router = APIRouter(prefix="/mapa", tags=["mapa"])
