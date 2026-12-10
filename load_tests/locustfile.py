"""Authenticated, read-only load against the actual license inventory API."""

import os

from locust import HttpUser, between, task
from locust.exception import StopUser


class LicenseUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        with self.client.post(
            "/api/auth/login",
            json={
                "login": os.environ.get("LOAD_LOGIN", "admin"),
                "password": os.environ["LOAD_PASSWORD"],
            },
            name="POST /api/auth/login",
            catch_response=True,
            timeout=30,
        ) as response:
            if response.status_code != 200:
                response.failure("Authentication failed (credentials omitted)")
                raise StopUser()
            try:
                token = response.json()["token"]
            except (ValueError, KeyError, TypeError):
                response.failure("Authentication returned no token")
                raise StopUser() from None
            self.client.headers.update({"Authorization": "Bearer " + token})

    @task(5)
    def state(self):
        self.client.get("/api/state", name="GET /api/state", timeout=30)

    @task(3)
    def licenses(self):
        self.client.get("/api/licenses", name="GET /api/licenses", timeout=30)

    @task(2)
    def installations(self):
        self.client.get("/api/installations", name="GET /api/installations", timeout=30)

    def on_stop(self):
        if "Authorization" in self.client.headers:
            self.client.post("/api/auth/logout", name="POST /api/auth/logout", timeout=30)
