from django.urls import path

from . import views

urlpatterns = [
    # Feed
    path("feed/", views.list_stories, name="stories-feed"),

    # My stories
    path("me/", views.list_my_stories, name="stories-me"),

    # CRUD (JSON-only create; delete by id)
    path("create/", views.create_story, name="stories-create"),
    path("delete/<int:story_id>/", views.delete_story, name="stories-delete"),
]

