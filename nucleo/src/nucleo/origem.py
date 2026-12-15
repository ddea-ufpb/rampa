"""Identifica de onde veio a requisição, para limites por origem, sem guardar o IP."""

import hashlib
import hmac
import ipaddress
import logging

from fastapi import Request

from nucleo.config import get_settings, get_settings_auth

logger = logging.getLogger("rampa")


def pseudonimo(valor: str) -> str:
    """HMAC com chave do servidor: um hash simples de IPv4 seria revertido por força bruta."""
    segredo = get_settings_auth().jwt_secret.get_secret_value().encode()
    chave = hmac.digest(segredo, b"rampa:origem", hashlib.sha256)
    return hmac.new(chave, valor.encode(), hashlib.sha256).hexdigest()[:32]


def _rede(ip: str) -> str:
    """IPv6 vira o prefixo /64: um único usuário controla o bloco inteiro."""
    endereco = ipaddress.ip_address(ip)
    if isinstance(endereco, ipaddress.IPv6Address):
        if endereco.ipv4_mapped:
            return str(endereco.ipv4_mapped)
        return str(ipaddress.ip_network((endereco.packed, 64), strict=False))
    return str(endereco)


def _ip(request: Request) -> str:
    cadeia = [
        valor.strip()
        for linha in request.headers.getlist("x-forwarded-for")
        for valor in linha.split(",")
    ]
    conexao = request.client.host if request.client else "desconhecido"
    if not cadeia:
        return conexao
    posicao = get_settings().posicao_visitante
    try:
        return _rede(cadeia[-posicao])
    except (IndexError, ValueError):
        # A cadeia do Render mudou. Cai na conexão (um proxy): restringe demais, nunca de menos.
        logger.error("X-Forwarded-For com %d valores; esperado ao menos %d", len(cadeia), posicao)
        return conexao


def origem_visitante(request: Request) -> str:
    """Dependência FastAPI: pseudônimo estável da origem."""
    return pseudonimo(_ip(request))
