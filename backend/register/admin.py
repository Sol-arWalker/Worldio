from django.contrib import admin
from .models import UserSignUp, UserLogin

# Register your models here.
admin.site.register(UserSignUp)
admin.site.register(UserLogin)
