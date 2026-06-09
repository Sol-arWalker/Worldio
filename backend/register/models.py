from django.db import models
from django.core.validators import MinLengthValidator
from django.contrib.auth.models import AbstractUser


# Create your models here.
class UserSignUp(AbstractUser):
    # AbstractUser already provides most fields.
    # We override email/username constraints only.

    email = models.EmailField(unique=True)
    username = models.CharField(unique=True, blank=False, max_length=150)

    # Prevent E304 reverse accessor clashes with Django's built-in auth.User
    # (your project currently uses both auth.User and this custom user model).
    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        related_name="register_users",
        related_query_name="register_user",
        verbose_name="groups",
        help_text="The groups this user belongs to.",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="register_users",
        related_query_name="register_user",
        verbose_name="user permissions",
        help_text="Specific permissions for this user.",
    )

    profile_picture = models.ImageField(
        upload_to="profiles/",
        blank=True,
        null=True,
    )



class UserLogin(models.Model):
    account = models.ForeignKey(UserSignUp, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

