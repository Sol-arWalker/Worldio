from django.contrib import admin
from .models import AvatarAsset, UserAvatar, AvatarUnlock, AvatarPosition

# Register your models here.
admin.site.register(AvatarAsset)
admin.site.register(UserAvatar)
admin.site.register(AvatarUnlock)
admin.site.register(AvatarPosition)
