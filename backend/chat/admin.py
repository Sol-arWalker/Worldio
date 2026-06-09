from django.contrib import admin
from .models import Conversation, UserDeviceKey, Message

# Register your models here.
admin.site.register(Conversation)
admin.site.register(UserDeviceKey)
admin.site.register(Message)
