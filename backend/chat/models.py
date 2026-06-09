from django.db import models
from django.conf import settings


class Conversation(models.Model):
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="conversations"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    is_group = models.BooleanField(default=False)

    def __str__(self):
        return f"Conversation {self.id}"
    

class UserDeviceKey(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="device_keys"
    )

    device_id = models.CharField(max_length=255)

    public_key = models.TextField()  # for encrypting messages to this device

    created_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return str(self.user)
    
class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    ciphertext = models.TextField()  # ENCRYPTED message content

    iv = models.TextField(blank=True)  # initialization vector (if using AES)

    message_type = models.CharField(
        max_length=20,
        choices=[
            ("text", "Text"),
            ("image", "Image"),
            ("file", "File"),
        ],
        default="text"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message {self.id}"
    

class EncryptedMessageKey(models.Model):
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="recipient_keys"
    )

    recipient_device = models.ForeignKey(
        UserDeviceKey,
        on_delete=models.CASCADE
    )

    encrypted_key = models.TextField()

    def __str__(self):
        return super().__str__()