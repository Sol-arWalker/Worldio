from django.urls import path

from . import views

urlpatterns = [
    # lightweight user registration / auth endpoints live in views.py
    # (actual view names must exist; if you rename them, update these routes)
    path("signup/", views.signup, name="register-signup"),
    path("login/", views.login, name="register-login"),
    path("logout/", views.logout, name="register-logout"),
]

