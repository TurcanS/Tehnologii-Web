from django.urls import path

from .views import home, links_page, login_page, register_page, settings_page, usage_page

urlpatterns = [
    path("", home, name="home"),
    path("login/", login_page, name="login"),
    path("register/", register_page, name="register"),
    path("usage/", usage_page, name="usage"),
    path("settings/", settings_page, name="settings"),
    path("links/", links_page, name="links"),
]
