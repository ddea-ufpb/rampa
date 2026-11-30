"""Router HTTP do módulo moderacao. Endpoints de negócio chegam nas fases 2–5 (ver openapi.yaml)."""

from fastapi import APIRouter

router = APIRouter(prefix="/moderacao", tags=["moderacao"])
