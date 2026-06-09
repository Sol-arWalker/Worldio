from django.urls import path

from . import views

urlpatterns = [
    path("", views.list_trophies, name="trophies-list"),
    path("mine/", views.list_trophies, name="trophies-list-mine"),
    path("my/", views.my_trophies, name="trophies-my"),
    path("claim/", views.claim_trophy, name="trophies-claim"),
    path("availability/", views.availability, name="trophies-availability"),
]


