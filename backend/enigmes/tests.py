import io
from unittest import mock

import fakeredis
from channels.layers import channel_layers
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from .models import Enigme
from .routing import websocket_urlpatterns

IN_MEMORY_LAYER = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
CORRECT = {
    "suspect": "lunaire-anis",
    "weapon": "lunaire-ticket-punch",
    "location": "lunaire-luggage-van",
    "motive": "lunaire-hide-secret",
}


class DemoCaseMixin:
    def setUp(self):
        super().setUp()
        call_command("seed_demo", stdout=io.StringIO())
        self.enigme = Enigme.objects.get()
        self.redis_server = fakeredis.FakeServer()
        self.redis = fakeredis.FakeRedis(server=self.redis_server, decode_responses=True)
        patcher = mock.patch("enigmes.views.redis_client", self.redis)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = APIClient()


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class EnigmeAPITests(DemoCaseMixin, TestCase):
    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=io.StringIO())
        self.assertEqual(Enigme.objects.count(), 1)

    def test_list_has_teaser(self):
        data = self.client.get("/api/enigmes/").json()
        self.assertEqual(data[0]["title"], "LAST CALL ON LE LUNAIRE")
        self.assertEqual(data[0]["suspects_count"], 4)
        self.assertTrue(data[0]["teaser"])

    def test_detail_keeps_author_order_and_hides_solution(self):
        data = self.client.get(f"/api/enigmes/{self.enigme.pk}/").json()
        self.assertNotIn("solution", data)
        self.assertEqual([x["slug"] for x in data["suspects"]], self.enigme.suspects)

    def test_detail_404(self):
        self.assertEqual(self.client.get("/api/enigmes/999/").status_code, 404)

    def test_check_wrong_accusation(self):
        wrong = dict(CORRECT, suspect="lunaire-oriel")
        data = self.client.post(f"/api/enigmes/{self.enigme.pk}/check/", wrong, format="json").json()
        self.assertEqual(data, {"correct": False})

    def test_check_right_accusation_reveals_solution(self):
        data = self.client.post(f"/api/enigmes/{self.enigme.pk}/check/", CORRECT, format="json").json()
        self.assertTrue(data["correct"])
        self.assertEqual(data["solution"]["murder_id"], 2)

    def test_check_requires_all_fields(self):
        res = self.client.post(f"/api/enigmes/{self.enigme.pk}/check/", {"suspect": "x"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_create_game_validates_input(self):
        self.assertEqual(self.client.post("/api/enigmes/games/create/", {}, format="json").status_code, 400)
        res = self.client.post("/api/enigmes/games/create/", {"enigme_id": 999}, format="json")
        self.assertEqual(res.status_code, 404)

    def test_create_then_lookup_game(self):
        res = self.client.post("/api/enigmes/games/create/", {"enigme_id": self.enigme.pk}, format="json")
        self.assertEqual(res.status_code, 201)
        code = res.json()["code"]
        self.assertGreater(self.redis.ttl(f"game:{code}"), 0)

        data = self.client.get(f"/api/enigmes/games/{code.lower()}/").json()
        self.assertEqual(data["enigme_id"], self.enigme.pk)
        self.assertEqual(self.client.get("/api/enigmes/games/NOPE0/").status_code, 404)


@override_settings(CHANNEL_LAYERS=IN_MEMORY_LAYER, STORAGES={
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class GameConsumerTests(DemoCaseMixin, TransactionTestCase):
    def setUp(self):
        super().setUp()
        channel_layers.backends.clear()
        self.async_redis = fakeredis.FakeAsyncRedis(server=self.redis_server, decode_responses=True)
        patcher = mock.patch("enigmes.consumers.redis", self.async_redis)
        patcher.start()
        self.addCleanup(patcher.stop)
        res = self.client.post("/api/enigmes/games/create/", {"enigme_id": self.enigme.pk}, format="json")
        self.code = res.json()["code"]

    def communicator(self, code=None):
        return WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/game/{code or self.code}/")

    async def test_unknown_game_is_closed_with_4004(self):
        ws = self.communicator("ZZZZZ")
        connected, _ = await ws.connect()
        self.assertTrue(connected)
        closed = await ws.receive_output()
        self.assertEqual(closed, {"type": "websocket.close", "code": 4004})

    async def test_patch_and_chat_reach_other_players(self):
        alice, bob = self.communicator(), self.communicator()
        await alice.connect()
        init = await alice.receive_json_from()
        self.assertEqual(init["type"], "init")
        self.assertEqual(init["enigmeId"], self.enigme.pk)
        await alice.receive_json_from()  # presence

        await bob.connect()
        init_bob = await bob.receive_json_from()
        self.assertEqual(init_bob["startTime"], init["startTime"])
        self.assertEqual(init_bob["players"], 2)
        await bob.receive_json_from()   # presence
        await alice.receive_json_from()  # presence

        await alice.send_json_to({"type": "patch", "patch": {"crossed": {"0": True}, "hacker": 1}})
        msg = await bob.receive_json_from()
        self.assertEqual(msg, {"type": "patch", "patch": {"crossed": {"0": True}}})
        self.assertTrue(await alice.receive_nothing())  # no echo to the sender

        await bob.send_json_to({"type": "chat", "chat": "  It was the Professor!  ", "author": "Bob"})
        for ws in (alice, bob):
            msg = await ws.receive_json_from()
            self.assertEqual(msg["message"]["text"], "It was the Professor!")
            self.assertEqual(msg["message"]["author"], "Bob")

        await alice.disconnect()
        await bob.disconnect()

        # The game survives everyone leaving (page refresh), with its progress.
        carol = self.communicator()
        await carol.connect()
        init = await carol.receive_json_from()
        self.assertEqual(init["state"]["crossed"], {"0": True})
        self.assertEqual(len(init["chat"]), 1)
        await carol.disconnect()
