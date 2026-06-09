from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from frontend.views import (
    AccountsCenterView,
    AvatarsView,
    DashboardView,
    MapsView,
    MusicView,
    NotificationsView,
    StoriesView,
    TrophiesView,
)






urlpatterns = [
    path('admin/', admin.site.urls),

    # Frontend pages (templates served by the backend Django instance)
    path('', TemplateView.as_view(template_name='home/home.html'), name='home-index'),


    path('home/', TemplateView.as_view(template_name='home/home.html'), name='home-home'),

    path('home/chat', TemplateView.as_view(template_name='home/chat.html'), name='home-chat'),
    path('home/chat/', TemplateView.as_view(template_name='home/chat.html'), name='home-chat-slash'),


    # Auth pages
    path('home/signup', TemplateView.as_view(template_name='home/signup.html'), name='home-signup'),
    path('home/login', TemplateView.as_view(template_name='home/login.html'), name='login'),
    path('home/forgotpassword', TemplateView.as_view(template_name='home/forgotpassword.html'), name='forgotpassword'),

    # django-allauth routes (Google/Apple OAuth)
    path('accounts/', include('allauth.urls')),


    # Static informational pages

    path('home/terms', TemplateView.as_view(template_name='home/terms.html'), name='terms'),
    path('home/privacy', TemplateView.as_view(template_name='home/privacy.html'), name='privacy'),
    path('home/contact', TemplateView.as_view(template_name='home/contact.html'), name='contact'),

    # Existing pages

    path('home/register', TemplateView.as_view(template_name='home/register.html'), name='home-register'),

    path('home/accounts', AccountsCenterView.as_view(), name='home-accounts'),
    path('home/maps', MapsView.as_view(), name='home-maps'),
    path('home/music', MusicView.as_view(), name='home-music'),
    path('home/notifications', NotificationsView.as_view(), name='home-notifications'),
    path('home/stories', StoriesView.as_view(), name='home-stories'),
    path('home/trophies', TrophiesView.as_view(), name='home-trophies'),
    path('home/avatars', AvatarsView.as_view(), name='home-avatars'),
    # Dashboard
    path('home/dashboard', DashboardView.as_view(), name='dashboard'),
    path('home/home', DashboardView.as_view(), name='home-home'),



    # App APIs
    path('api/accounts/', include('accounts.urls')),
    path('api/notifications/', include('notifications.urls')),

    # Chat
    path('api/chat/', include('chat.urls')),

    # Avatars
    path('api/avatars/', include('avatars.urls')),

    # Maps (regions)
    path('api/maps/', include('maps.urls')),

    # Music
    path('api/music/', include('music.urls')),

    # Stories
    path('api/stories/', include('stories.urls')),

    # Trophies
    path('api/trophies/', include('trophies.urls')),

    # Register
    path('api/register/', include('register.urls')),

    # Analytics
    path('api/analytics/', include('analytics.urls')),

]









