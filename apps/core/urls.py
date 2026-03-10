from django.urls import path

from .views import (
    home,
    links_page,
    login_page,
    logout_view,
    recap_page,
    recap_refresh,
    register_page,
    settings_page,
    spotify_auth,
    spotify_callback,
    spotify_disconnect,
    usage_page,
)

urlpatterns = [
    path("", home, name="home"),
    path("login/", login_page, name="login"),
    path("register/", register_page, name="register"),
    path("logout/", logout_view, name="logout"),
    path("usage/", usage_page, name="usage"),
    path("settings/", settings_page, name="settings"),
    path("links/", links_page, name="links"),
    path("recap/", recap_page, name="recap"),
    path("recap/refresh/", recap_refresh, name="recap_refresh"),
    path("spotify/auth/", spotify_auth, name="spotify_auth"),
    path("spotify/callback/", spotify_callback, name="spotify_callback"),
    path("spotify/disconnect/", spotify_disconnect, name="spotify_disconnect"),
]
