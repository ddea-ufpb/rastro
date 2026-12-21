"""Carga de uso do Rastro (C-06): o caminho de um morador e o de um jornalista.

Baseline local (Compose de pé, dados reais):
    uvx --from locust==2.* locust -f qualidade/locustfile.py --headless \\
        -H http://127.0.0.1:8000 -u 20 -r 5 -t 60s --csv qualidade/resultados/base

Lê só a API. Não cria assinaturas: em produção, isso escreveria no banco.
"""

import random

from locust import HttpUser, between, task

MUNICIPIOS = ["2507507", "2504009", "2513703", "2503209", "2510808", "2516201"]


class Morador(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.emendas: list[str] = []

    @task(3)
    def cidade(self) -> None:
        codigo = random.choice(MUNICIPIOS)
        self.client.get(f"/api/v1/municipios/{codigo}", name="/municipios/[codigo]")
        r = self.client.get(
            f"/api/v1/municipios/{codigo}/emendas", name="/municipios/[codigo]/emendas"
        )
        if r.ok:
            self.emendas = [e["id_emenda"] for e in r.json()["itens"]] or self.emendas

    @task(4)
    def emenda(self) -> None:
        if self.emendas:
            self.client.get(f"/api/v1/emendas/{random.choice(self.emendas)}", name="/emendas/[id]")

    @task(1)
    def busca(self) -> None:
        self.client.get("/api/v1/municipios", params={"q": random.choice(["joao", "camp", "sa"])})

    @task(1)
    def termos(self) -> None:
        self.client.get("/api/v1/termos")


class Jornalista(HttpUser):
    wait_time = between(2, 5)
    weight = 1

    @task
    def citar(self) -> None:
        r = self.client.get("/api/v1/municipios/2507507/emendas", params={"estado": "paga"},
                            name="/municipios/[codigo]/emendas?estado")
        if r.ok and r.json()["itens"]:
            id_emenda = random.choice(r.json()["itens"])["id_emenda"]
            self.client.get(f"/api/v1/emendas/{id_emenda}/citacao", name="/emendas/[id]/citacao")
        self.client.get("/api/v1/mudancas")
