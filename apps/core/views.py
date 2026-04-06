import json
import uuid
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from . import spotify
from .models import SpotifyConnection, SpotifyRecapData

RECAP_CACHE_MINUTES = 30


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


# ── Spotify OAuth ──────────────────────────────────────────────

@login_required
def spotify_auth(request):
    state = str(uuid.uuid4())
    request.session["spotify_oauth_state"] = state
    return redirect(spotify.get_auth_url(state))


@login_required
def spotify_callback(request):
    error = request.GET.get("error")
    if error:
        return redirect("links")

    state = request.GET.get("state", "")
    expected = request.session.pop("spotify_oauth_state", None)
    if not expected or state != expected:
        return redirect("links")

    code = request.GET.get("code", "")
    if not code:
        return redirect("links")

    try:
        token_data = spotify.exchange_code(code)
    except Exception:
        return redirect("links")

    conn, _ = SpotifyConnection.objects.get_or_create(user=request.user)
    conn.access_token = token_data["access_token"]
    conn.refresh_token = token_data.get("refresh_token", "")
    conn.token_expires_at = timezone.now() + timedelta(seconds=token_data.get("expires_in", 3600))
    conn.connected = True
    conn.connected_at = timezone.now()
    conn.save()

    try:
        profile = spotify.fetch_user_profile(conn)
        conn.spotify_user_id = profile.get("id", "")
        conn.spotify_display_name = profile.get("display_name", "") or profile.get("id", "")
        conn.save()
    except Exception:
        pass

    return redirect("links")


@login_required
def spotify_disconnect(request):
    if request.method != "POST":
        return redirect("links")

    try:
        conn = SpotifyConnection.objects.get(user=request.user)
        conn.connected = False
        conn.access_token = ""
        conn.refresh_token = ""
        conn.token_expires_at = None
        conn.spotify_user_id = ""
        conn.spotify_display_name = ""
        conn.connected_at = None
        conn.save()
    except SpotifyConnection.DoesNotExist:
        pass

    SpotifyRecapData.objects.filter(user=request.user).delete()
    return redirect("links")


# ── Pages ──────────────────────────────────────────────────────

@login_required
def links_page(request):
    conn, _ = SpotifyConnection.objects.get_or_create(user=request.user)
    cache, _ = SpotifyRecapData.objects.get_or_create(user=request.user)
    recap_share_url = request.build_absolute_uri(f"/recap/{cache.share_token}/")
    return render(request, "core/links.html", {"spotify": conn, "recap_share_url": recap_share_url})


@login_required
def recap_page(request):
    conn, _ = SpotifyConnection.objects.get_or_create(user=request.user)
    if not conn.connected:
        return render(request, "core/recap.html", {"spotify": conn, "data": None})

    cache, _ = SpotifyRecapData.objects.get_or_create(user=request.user)
    stale = (
        not cache.fetched_at
        or timezone.now() - cache.fetched_at > timedelta(minutes=RECAP_CACHE_MINUTES)
    )

    error = None
    if stale or not cache.data:
        try:
            cache.data = spotify.fetch_recap_data(conn)
            cache.fetched_at = timezone.now()
            cache.save()
        except Exception as exc:
            error = f"Could not fetch Spotify data: {exc}"

    data = cache.data if cache.data else None
    score = data.get("obscurity_score", 0) if data else 0
    gauge_offset = round(628 - (628 * score / 100))

    return render(request, "core/recap.html", {
        "spotify": conn,
        "data": data,
        "data_json": json.dumps(data) if data else "null",
        "fetched_at": cache.fetched_at,
        "gauge_offset": gauge_offset,
        "error": error,
    })


@login_required
def recap_refresh(request):
    if request.method != "POST":
        return redirect("recap")

    conn = SpotifyConnection.objects.filter(user=request.user, connected=True).first()
    if not conn:
        return redirect("recap")

    try:
        data = spotify.fetch_recap_data(conn)
        cache, _ = SpotifyRecapData.objects.get_or_create(user=request.user)
        cache.data = data
        cache.fetched_at = timezone.now()
        cache.save()
    except Exception:
        pass

    return redirect("recap")


@login_required
def usage_page(request):
    return redirect("recap")


@login_required
def settings_page(request):
    return render(request, "core/settings.html")


def public_recap_page(request, token):
    cache = get_object_or_404(SpotifyRecapData, share_token=token)
    owner = cache.user

    data = cache.data if cache.data else None
    fetched_at = cache.fetched_at

    score = data.get("obscurity_score", 0) if data else 0
    gauge_offset = round(628 - (628 * score / 100))

    return render(request, "core/recap.html", {
        "data": data,
        "data_json": json.dumps(data) if data else "null",
        "fetched_at": fetched_at,
        "gauge_offset": gauge_offset,
        "is_public": True,
        "owner_name": owner.first_name or owner.username,
    })
