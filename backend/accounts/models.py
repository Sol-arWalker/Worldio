from django.db import models
from django.conf import settings


# Create your models here.
class Accounts(models.Model):
    """Lightweight profile/account linkage.

    This app should reference the configured user model rather than importing
    a module named `register`.
    """

    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="accounts",
    )
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return str(self.account)

