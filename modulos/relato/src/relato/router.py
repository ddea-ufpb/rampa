"""Router HTTP do módulo relato. Endpoints de negócio chegam nas fases 2–5 (ver openapi.yaml)."""

from fastapi import APIRouter

router = APIRouter(prefix="", tags=["relato"])
