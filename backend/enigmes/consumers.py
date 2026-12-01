import json
import time

from channels.generic.websocket import AsyncWebsocketConsumer

from redis_client import async_redis_client as redis

from . import games

# Custom close code the frontend recognises ("this game does not exist").
CLOSE_GAME_NOT_FOUND = 4004


class GameConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.code = games.normalize_code(self.scope["url_route"]["kwargs"]["code"])
        self.keys = games.keys(self.code)
        self.room = f"game_{self.code}"
        self.joined = False

        raw_meta = await redis.get(self.keys["meta"])
        if not raw_meta:
            # Accept first so the close code reaches the browser.
            await self.accept()
            await self.close(code=CLOSE_GAME_NOT_FOUND)
            return
        meta = json.loads(raw_meta)

        await self.channel_layer.group_add(self.room, self.channel_name)
        await self.accept()
        self.joined = True

        now = time.time()
        pipe = redis.pipeline()
        # The timer starts with the first detective and never restarts,
        # even if everybody refreshes the page.
        pipe.set(self.keys["start"], now, nx=True, ex=games.ttl())
        pipe.incr(self.keys["players"])
        pipe.get(self.keys["start"])
        pipe.hgetall(self.keys["state"])
        pipe.lrange(self.keys["chat"], 0, -1)
        _, players, start, raw_state, raw_chat = await pipe.execute()
        await self.refresh_ttl()

        await self.send(json.dumps({
            "type": "init",
            "enigmeId": meta.get("enigme_id"),
            "state": games.decode_state(raw_state),
            "chat": [json.loads(m) for m in raw_chat],
            "startTime": float(start or now),
            "serverTime": now,
            "players": players,
        }))
        await self.announce_presence(players)

    async def disconnect(self, close_code):
        if not getattr(self, "joined", False):
            return
        await self.channel_layer.group_discard(self.room, self.channel_name)
        players = await redis.decr(self.keys["players"])
        if players < 0:
            await redis.set(self.keys["players"], 0, keepttl=True)
            players = 0
        # The game is NOT deleted when the last player leaves: a refresh or a
        # flaky connection must not destroy everyone's progress. The TTL
        # takes care of abandoned games.
        await self.announce_presence(players)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "")
        except ValueError:
            return
        if not isinstance(data, dict):
            return

        if not await redis.exists(self.keys["meta"]):
            await self.close(code=CLOSE_GAME_NOT_FOUND)
            return

        kind = data.get("type")
        if kind == "patch":
            await self.handle_patch(data.get("patch"))
        elif kind == "state":
            # Legacy clients send the whole state: treat it as a big patch.
            await self.handle_patch(data.get("state"))
        elif kind == "chat":
            await self.handle_chat(data.get("chat"), data.get("author"))
        elif kind == "ping":
            await self.send(json.dumps({"type": "pong", "serverTime": time.time()}))
            return

        await self.refresh_ttl()

    async def handle_patch(self, patch):
        patch = games.clean_patch(patch)
        if not patch:
            return
        # HSET only touches the fields that changed, so two detectives editing
        # different parts of the case never overwrite each other.
        await redis.hset(self.keys["state"], mapping=games.encode_state(patch))
        await self.channel_layer.group_send(self.room, {
            "type": "broadcast_patch",
            "patch": patch,
            "sender": self.channel_name,
        })

    async def handle_chat(self, text, author):
        message = games.clean_chat_message(text, author, time.time())
        if message is None:
            return
        pipe = redis.pipeline()
        pipe.rpush(self.keys["chat"], json.dumps(message))
        pipe.ltrim(self.keys["chat"], -games.CHAT_HISTORY, -1)
        await pipe.execute()
        await self.channel_layer.group_send(self.room, {
            "type": "broadcast_chat",
            "message": message,
        })

    async def refresh_ttl(self):
        pipe = redis.pipeline()
        for key in self.keys.values():
            pipe.expire(key, games.ttl())
        await pipe.execute()

    async def announce_presence(self, players):
        await self.channel_layer.group_send(self.room, {
            "type": "broadcast_players",
            "players": max(int(players), 0),
        })

    # --- group event handlers -------------------------------------------

    async def broadcast_patch(self, event):
        # The sender already applied its own change locally; echoing it back
        # could undo a newer local edit made in the meantime.
        if event.get("sender") == self.channel_name:
            return
        await self.send(json.dumps({"type": "patch", "patch": event["patch"]}))

    async def broadcast_chat(self, event):
        await self.send(json.dumps({"type": "message", "message": event["message"]}))

    async def broadcast_players(self, event):
        await self.send(json.dumps({"type": "presence", "players": event["players"]}))
