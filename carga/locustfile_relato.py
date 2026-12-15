"""Cenário de POST /api/relatos com login. Rode por `make carga-relato`, que prepara e confere."""

import itertools
import json
import math
import os
import random
import time

from locust import FastHttpUser, events, task

with open(os.environ["CARGA_TOKENS"]) as _arquivo:
    TOKENS = json.load(_arquivo)
SAIDA = os.environ["CARGA_IDS"]
CATEGORIAS = ["rampa", "piso_tatil", "elevador", "banheiro"]

_proximo = itertools.cycle(TOKENS)
_aceitos: list[str] = []


class Cidadao(FastHttpUser):
    # 1 envio por segundo por usuário: a vazão pedida é o número de usuários. Cada um tem seu
    # instante fixo no segundo; com constant_throughput todos se alinhavam numa rajada só.
    def wait_time(self) -> float:
        self.proximo_envio += 1
        return max(0.0, self.proximo_envio - time.perf_counter())

    def on_start(self) -> None:
        agora = time.perf_counter()
        self.proximo_envio = math.floor(agora) + 1 + random.random()
        time.sleep(self.proximo_envio - agora)

    @task
    def enviar(self) -> None:
        # Uma conta por envio, em rodízio: cada conta aceita até 60 relatos por hora.
        autorizacao = {"Authorization": f"Bearer {next(_proximo)}"}
        corpo = {
            "latitude": random.uniform(-7.2, -7.05),
            "longitude": random.uniform(-34.9, -34.8),
            "categoria": random.choice(CATEGORIAS),
            "descricao": "relato de carga",
        }
        with self.client.post(
            "/api/relatos", json=corpo, headers=autorizacao, catch_response=True
        ) as resposta:
            if resposta.status_code == 202:
                _aceitos.append(resposta.json()["id"])
            else:
                resposta.failure(f"status {resposta.status_code}")


@events.quitting.add_listener
def _gravar(**_) -> None:
    with open(SAIDA, "w") as arquivo:
        json.dump(_aceitos, arquivo)
