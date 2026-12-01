from rest_framework import serializers

from .models import Enigme, Location, Motive, Suspect, Weapon


class SuspectSerializer(serializers.ModelSerializer):
    icon = serializers.ImageField(read_only=True)

    class Meta:
        model = Suspect
        fields = ["slug", "name", "description", "height", "handedness", "eye_color", "hair_color", "sign", "icon"]


class LocationSerializer(serializers.ModelSerializer):
    icon = serializers.ImageField(read_only=True)

    class Meta:
        model = Location
        fields = ["slug", "name", "description", "indoor", "icon"]


class WeaponSerializer(serializers.ModelSerializer):
    icon = serializers.ImageField(read_only=True)

    class Meta:
        model = Weapon
        fields = ["slug", "name", "description", "weight", "material", "icon"]


class MotiveSerializer(serializers.ModelSerializer):
    icon = serializers.ImageField(read_only=True)

    class Meta:
        model = Motive
        fields = ["slug", "name", "description", "icon"]


def ordered(model, serializer_class, slugs, context):
    """Fetch objects by slug, keeping the order chosen by the puzzle author."""
    slugs = slugs or []
    position = {slug: i for i, slug in enumerate(slugs)}
    objects = sorted(model.objects.filter(slug__in=slugs), key=lambda o: position[o.slug])
    return serializer_class(objects, many=True, context=context).data


class EnigmeSerializer(serializers.ModelSerializer):
    """Everything needed to play. The solution is deliberately left out."""

    suspects = serializers.SerializerMethodField()
    locations = serializers.SerializerMethodField()
    weapons = serializers.SerializerMethodField()
    motives = serializers.SerializerMethodField()

    class Meta:
        model = Enigme
        fields = ["id", "title", "story", "clues_and_evidence", "statements",
                  "suspects", "locations", "weapons", "motives"]

    def get_suspects(self, obj):
        return ordered(Suspect, SuspectSerializer, obj.suspects, self.context)

    def get_locations(self, obj):
        return ordered(Location, LocationSerializer, obj.locations, self.context)

    def get_weapons(self, obj):
        return ordered(Weapon, WeaponSerializer, obj.weapons, self.context)

    def get_motives(self, obj):
        return ordered(Motive, MotiveSerializer, obj.motives, self.context)


class SolutionSerializer(serializers.Serializer):
    """Revealed only after a correct accusation."""

    def to_representation(self, instance):
        solution = instance.solution or {}
        return {
            "murder_id": solution.get("murder_id"),
            "story": solution.get("story", ""),
            "description": solution.get("description", ""),
            "cases": solution.get("cases", []),
        }


class EnigmeListSerializer(serializers.ModelSerializer):
    teaser = serializers.SerializerMethodField()
    suspects_count = serializers.SerializerMethodField()

    class Meta:
        model = Enigme
        fields = ["id", "title", "teaser", "suspects_count"]

    def get_teaser(self, obj):
        story = (obj.story or "").strip()
        if len(story) <= 140:
            return story
        return story[:140].rsplit(" ", 1)[0] + "…"

    def get_suspects_count(self, obj):
        return len(obj.suspects or [])
