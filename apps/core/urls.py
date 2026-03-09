from django.urls import path

from .views import (
    home,
    links_page,
    login_page,
    logout_view,
    register_page,
    settings_page,
    spotify_connect,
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
    path("spotify/connect/", spotify_connect, name="spotify_connect"),
]
