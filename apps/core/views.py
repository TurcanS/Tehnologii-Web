from django.shortcuts import render


def home(request):
    return render(request, "core/home.html")


def login_page(request):
    return render(request, "core/login.html")


def register_page(request):
    return render(request, "core/register.html")


def usage_page(request):
    return render(request, "core/usage.html")


def settings_page(request):
    return render(request, "core/settings.html")


def links_page(request):
    return render(request, "core/links.html")
