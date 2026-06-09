from __future__ import annotations

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpRequest
from django.views.generic import TemplateView


class _BaseAuthedPage(LoginRequiredMixin, TemplateView):
    login_url = "/home/login"
    redirect_field_name = None


    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        request: HttpRequest = self.request
        ctx["user"] = request.user
        return ctx


class AccountsCenterView(_BaseAuthedPage):
    template_name = "home/accounts.html"


class DashboardView(_BaseAuthedPage):
    template_name = "home/dashboard.html"


class TrophiesView(_BaseAuthedPage):
    template_name = "home/trophies.html"


class MusicView(_BaseAuthedPage):
    template_name = "home/music.html"


class MapsView(_BaseAuthedPage):
    template_name = "home/maps.html"


class StoriesView(_BaseAuthedPage):
    template_name = "home/stories.html"


class ChatView(_BaseAuthedPage):
    template_name = "home/chat.html"


class AvatarsView(_BaseAuthedPage):
    template_name = "home/avatars.html"


class NotificationsView(_BaseAuthedPage):
    template_name = "home/notifications.html"

