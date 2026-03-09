from django.contrib.auth.models import User
from django.db import models


class SpotifyConnection(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="spotify")
    connected = models.BooleanField(default=False)
    spotify_username = models.CharField(max_length=150, blank=True)
    connected_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        state = "connected" if self.connected else "disconnected"
        return f"{self.user.email} — {state}"
