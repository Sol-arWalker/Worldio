"""
URL configuration for frontend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Frontend template routes
    path('home/', TemplateView.as_view(template_name='home/home.html'), name='home-index'),
    path('home/chat', TemplateView.as_view(template_name='home/chat.html'), name='home-chat'),
    path('home/register', TemplateView.as_view(template_name='home/register.html'), name='home-register'),
    path('home/accounts', TemplateView.as_view(template_name='home/accounts.html'), name='home-accounts'),
    path('home/maps', TemplateView.as_view(template_name='home/maps.html'), name='home-maps'),
    path('home/music', TemplateView.as_view(template_name='home/music.html'), name='home-music'),
    path('home/notifications', TemplateView.as_view(template_name='home/notifications.html'), name='home-notifications'),
    path('home/stories', TemplateView.as_view(template_name='home/stories.html'), name='home-stories'),
    path('home/trophies', TemplateView.as_view(template_name='home/trophies.html'), name='home-trophies'),
    path('home/avatars', TemplateView.as_view(template_name='home/avatars.html'), name='home-avatars'),
]

