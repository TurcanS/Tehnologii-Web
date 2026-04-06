import uuid

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class SpotifyConnection(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="spotify")
    connected = models.BooleanField(default=False)
    spotify_user_id = models.CharField(max_length=150, blank=True)
    spotify_display_name = models.CharField(max_length=150, blank=True)
    access_token = models.TextField(blank=True)
    refresh_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    connected_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        state = "connected" if self.connected else "disconnected"
        return f"{self.user.email} — {state}"

    @property
    def token_expired(self):
        if not self.token_expires_at:
            return True
        return timezone.now() >= self.token_expires_at


class SpotifyRecapData(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="recap_data")
    data = models.JSONField(default=dict)
    fetched_at = models.DateTimeField(null=True, blank=True)
    share_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    def __str__(self):
        return f"Recap for {self.user.email}"
