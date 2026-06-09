from django.urls import path

from . import views

urlpatterns = [
    path("me/", views.my_avatar, name="avatars-me"),
    path("set-parts/", views.set_avatar_parts, name="avatars-set-parts"),
    path("position/", views.update_position, name="avatars-position"),

    path(
        "unlocked/<str:category>/",
        views.unlocked_assets,
        name="avatars-unlocked-by-category",
    ),
    path(
        "unlocked/",
        views.unlocked_assets,
        name="avatars-unlocked",
    ),

    path("unlock/", views.unlock_asset, name="avatars-unlock"),
]

