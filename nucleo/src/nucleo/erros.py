"""Erros HTTP no schema `Erro` do contrato: {"detalhe": ..., "codigo": ...}."""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("rampa")


class ErroApi(Exception):
    def __init__(
        self, status: int, detalhe: str, codigo: str, headers: Mapping[str, str] | None = None
    ) -> None:
        super().__init__(detalhe)
        self.status = status
        self.detalhe = detalhe
        self.codigo = codigo
        self.headers = dict(headers) if headers else None


def _resposta(
    status: int, detalhe: str, codigo: str, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    # O nome de um campo extra vem do cliente e pode ter surrogate, que não é codificável.
    detalhe = detalhe.encode(errors="replace").decode()
    return JSONResponse({"detalhe": detalhe, "codigo": codigo}, status_code=status, headers=headers)


async def _tratar_erro_api(_: Request, erro: ErroApi) -> JSONResponse:
    return _resposta(erro.status, erro.detalhe, erro.codigo, erro.headers)


async def _tratar_http(_: Request, erro: HTTPException) -> JSONResponse:
    return _resposta(erro.status_code, str(erro.detail), f"http_{erro.status_code}", erro.headers)


async def _tratar_validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
    # Só caminho e mensagem: `input` e `ctx` devolveriam o valor enviado (ex.: a senha).
    problemas = [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in erro.errors()]
    return _resposta(422, "; ".join(problemas), "validacao")


class ErroInesperadoMiddleware:
    """Registra exceção não tratada e responde 500 no schema `Erro`.

    O 500 padrão do Starlette sai por fora do CORSMiddleware, e o navegador o mostra como erro de
    CORS. Este fica por dentro: adicione o CORSMiddleware depois de `instalar_tratadores`.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        iniciada = False

        async def enviar(mensagem: Message) -> None:
            nonlocal iniciada
            iniciada = iniciada or mensagem["type"] == "http.response.start"
            await send(mensagem)

        try:
            await self.app(scope, receive, enviar)
        except Exception:
            if iniciada:
                raise
            logger.exception("erro inesperado em %s %s", scope["method"], scope["path"])
            await _resposta(500, "Erro interno. Tente novamente.", "erro_interno")(
                scope, receive, send
            )


def instalar_tratadores(app: FastAPI) -> None:
    app.add_middleware(ErroInesperadoMiddleware)
    app.add_exception_handler(ErroApi, _tratar_erro_api)
    app.add_exception_handler(HTTPException, _tratar_http)
    app.add_exception_handler(RequestValidationError, _tratar_validacao)
