import json
import time

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from redis_client import redis_client

from . import games
from .models import Enigme
from .serializers import EnigmeListSerializer, EnigmeSerializer, SolutionSerializer

ACCUSATION_FIELDS = ("suspect", "weapon", "location", "motive")


def get_enigme(pk):
    try:
        return Enigme.objects.get(pk=pk)
    except Enigme.DoesNotExist:
        return None


class EnigmeListAPIView(APIView):
    def get(self, request):
        enigmes = Enigme.objects.order_by("id")
        return Response(EnigmeListSerializer(enigmes, many=True).data)


class EnigmeDetailAPIView(APIView):
    def get(self, request, pk):
        enigme = get_enigme(pk)
        if enigme is None:
            return Response({"error": "Enigme not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(EnigmeSerializer(enigme, context={"request": request}).data)


class CheckAccusationAPIView(APIView):
    """
    Validates an accusation server-side.

    The solution is no longer shipped with the puzzle (it was readable in the
    browser's network tab); it is only revealed once the accusation is right.
    """

    def post(self, request, pk):
        enigme = get_enigme(pk)
        if enigme is None:
            return Response({"error": "Enigme not found"}, status=status.HTTP_404_NOT_FOUND)

        accusation = {field: request.data.get(field) for field in ACCUSATION_FIELDS}
        missing = [field for field, value in accusation.items() if not value]
        if missing:
            return Response(
                {"error": f"Missing fields: {', '.join(missing)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        murder = enigme.murder_case()
        if murder is None:
            return Response(
                {"error": "This enigme has no valid solution configured"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        correct = all(murder.get(field) == accusation[field] for field in ACCUSATION_FIELDS)
        payload = {"correct": correct}
        if correct:
            payload["solution"] = SolutionSerializer(enigme).data
        return Response(payload)


class CreateGameAPIView(APIView):
    def post(self, request):
        enigme_id = request.data.get("enigme_id")
        try:
            enigme_id = int(enigme_id)
        except (TypeError, ValueError):
            return Response({"error": "enigme_id required"}, status=status.HTTP_400_BAD_REQUEST)

        if not Enigme.objects.filter(pk=enigme_id).exists():
            return Response({"error": "Enigme not found"}, status=status.HTTP_404_NOT_FOUND)

        meta = json.dumps({"enigme_id": enigme_id, "created": time.time()})
        for _ in range(10):
            code = games.generate_code()
            k = games.keys(code)
            # SET NX: never hijack a game that already uses this code.
            if redis_client.set(k["meta"], meta, ex=games.ttl(), nx=True):
                break
        else:
            return Response(
                {"error": "Could not allocate a game code, try again"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        pipe = redis_client.pipeline()
        pipe.hset(k["state"], mapping=games.encode_state(games.initial_state()))
        pipe.expire(k["state"], games.ttl())
        pipe.set(k["players"], 0, ex=games.ttl())
        pipe.execute()

        return Response({"code": code, "enigme_id": enigme_id}, status=status.HTTP_201_CREATED)


class GameDetailAPIView(APIView):
    """Lets a player join with just a code, from any page."""

    def get(self, request, code):
        code = games.normalize_code(code)
        raw = redis_client.get(games.keys(code)["meta"])
        if not raw:
            return Response({"error": "Game not found"}, status=status.HTTP_404_NOT_FOUND)
        meta = json.loads(raw)
        players = redis_client.get(games.keys(code)["players"]) or 0
        return Response({
            "code": code,
            "enigme_id": meta.get("enigme_id"),
            "players": max(int(players), 0),
        })
