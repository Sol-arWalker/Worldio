from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

# Map the frontend templates into the backend server.
# This keeps everything working together under ONE Django project (backend).
urlpatterns = [
    path("", include("frontend.urls")),
    path("home/", include("frontend.urls")),
    path("", include("backend.backend.urls")),
]

# Serve media/static in development if configured.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

