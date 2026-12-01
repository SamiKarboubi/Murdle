from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/enigmes/", include("enigmes.urls")),
]

if settings.SERVE_MEDIA:
    # Uploaded icons stored on disk (dev / Docker). In production they live
    # on Cloudinary and this route is disabled.
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
