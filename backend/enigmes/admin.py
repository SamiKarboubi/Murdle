from django.contrib import admin
from django.utils.html import format_html

from .models import Enigme, Location, Motive, Suspect, Weapon


class IconPreviewMixin:
    @admin.display(description="Icon")
    def icon_preview(self, obj):
        if not obj.icon:
            return "—"
        return format_html('<img src="{}" style="height:28px;width:28px;object-fit:contain" />', obj.icon.url)


@admin.register(Enigme)
class EnigmeAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "suspects_count", "murderer")
    search_fields = ("title", "story")

    @admin.display(description="Suspects")
    def suspects_count(self, obj):
        return len(obj.suspects or [])

    @admin.display(description="Murderer")
    def murderer(self, obj):
        case = obj.murder_case()
        return case.get("suspect") if case else "⚠ no valid murder_id"


@admin.register(Suspect)
class SuspectAdmin(IconPreviewMixin, admin.ModelAdmin):
    list_display = ("icon_preview", "name", "slug", "height", "handedness", "eye_color", "hair_color", "sign")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Location)
class LocationAdmin(IconPreviewMixin, admin.ModelAdmin):
    list_display = ("icon_preview", "name", "slug", "indoor")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Weapon)
class WeaponAdmin(IconPreviewMixin, admin.ModelAdmin):
    list_display = ("icon_preview", "name", "slug", "weight", "material")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Motive)
class MotiveAdmin(IconPreviewMixin, admin.ModelAdmin):
    list_display = ("icon_preview", "name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
