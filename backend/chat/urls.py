from django.urls import path

from . import views

urlpatterns = [
    # Conversations
    path("conversations/", views.list_conversations, name="chat-conversations"),
    path(
        "conversations/get-or-create/",
        views.get_or_create_conversation,
        name="chat-conversation-get-or-create",
    ),

    # Messages
    path(
        "conversations/<int:conversation_id>/messages/",
        views.list_messages,
        name="chat-messages",
    ),
    path("messages/send/", views.send_encrypted_message, name="chat-send-message"),

    # Devices / keys
    path(
        "devices/active-keys/<int:user_id>/",
        views.active_device_keys,
        name="chat-active-device-keys",
    ),
]

