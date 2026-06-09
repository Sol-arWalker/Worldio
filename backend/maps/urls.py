from django.urls import path

from . import views

urlpatterns = [
    # List / search
    path("regions/", views.regions, name="maps-regions"),
    path("regions/<int:region_id>/", views.region_detail, name="maps-region-detail"),
    path("landmarks/search/", views.search_landmarks, name="maps-landmarks-search"),
]

