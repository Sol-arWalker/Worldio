from django.urls import path

from . import views

urlpatterns = [
    # Accounts linkage
    path("me/", views.me, name="accounts-me"),
    path("upsert/", views.upsert_account, name="accounts-upsert"),
    path("set-active/", views.set_active, name="accounts-set-active"),
    path("status/", views.status, name="accounts-status"),
]

