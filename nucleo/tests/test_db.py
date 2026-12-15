import pytest
from nucleo.db import get_engine
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


async def test_erro_de_banco_nao_traz_os_parametros(conn):
    # `conn` só garante que o banco está acessível (ou pula o teste).
    with pytest.raises(DBAPIError) as erro:
        async with get_engine().connect() as conexao:
            await conexao.execute(
                text("SELECT 1/0 WHERE :email <> ''"), {"email": "ana@example.com"}
            )
    await get_engine().dispose()
    assert "ana@example.com" not in str(erro.value)
