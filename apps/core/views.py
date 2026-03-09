from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.utils import timezone

from .models import SpotifyConnection


def home(request):
    return render(request, "core/home.html")


def login_page(request):
    if request.user.is_authenticated:
        return redirect("home")

    error = None
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return redirect("home")
        error = "Invalid email or password."

    return render(request, "core/login.html", {"error": error})


def register_page(request):
    if request.user.is_authenticated:
        return redirect("home")

    error = None
    if request.method == "POST":
        display_name = request.POST.get("display_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")

        if not display_name:
            error = "Display name is required."
        elif not email:
            error = "Email is required."
        elif password1 != password2:
            error = "Passwords do not match."
        elif len(password1) < 8:
            error = "Password must be at least 8 characters."
        elif User.objects.filter(username=email).exists():
            error = "An account with this email already exists."
        else:
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password1,
                first_name=display_name,
            )
            login(request, user)
            return redirect("home")

    return render(request, "core/register.html", {"error": error})


def logout_view(request):
    if request.method == "POST":
        logout(request)
    return redirect("home")


@login_required
def links_page(request):
    spotify, _ = SpotifyConnection.objects.get_or_create(user=request.user)
    return render(request, "core/links.html", {"spotify": spotify})


@login_required
def spotify_connect(request):
    if request.method != "POST":
        return redirect("links")

    conn, _ = SpotifyConnection.objects.get_or_create(user=request.user)
    action = request.POST.get("action")

    if action == "connect":
        username = request.POST.get("spotify_username", "").strip()
        if not username:
            username = request.user.first_name or request.user.email
        conn.connected = True
        conn.spotify_username = username
        conn.connected_at = timezone.now()
        conn.save()
    elif action == "disconnect":
        conn.connected = False
        conn.spotify_username = ""
        conn.connected_at = None
        conn.save()

    return redirect("links")


@login_required
def usage_page(request):
    return render(request, "core/usage.html")


@login_required
def settings_page(request):
    return render(request, "core/settings.html")
