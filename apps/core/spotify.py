import base64
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE = "https://api.spotify.com/v1"
SCOPES = "user-top-read user-read-recently-played user-read-private"


def get_auth_url(state):
    params = {
        "client_id": settings.SPOTIFY_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "show_dialog": "true",
    }
    return f"{AUTH_URL}?{urlencode(params)}"


def _client_header():
    raw = f"{settings.SPOTIFY_CLIENT_ID}:{settings.SPOTIFY_CLIENT_SECRET}"
    b64 = base64.b64encode(raw.encode()).decode()
    return {"Authorization": f"Basic {b64}"}


def exchange_code(code):
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.SPOTIFY_REDIRECT_URI,
        },
        headers=_client_header(),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def refresh_access_token(connection):
    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": connection.refresh_token,
        },
        headers=_client_header(),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    connection.access_token = data["access_token"]
    connection.token_expires_at = timezone.now() + timedelta(seconds=data["expires_in"])
    if "refresh_token" in data:
        connection.refresh_token = data["refresh_token"]
    connection.save()


def _api_get(connection, endpoint, params=None):
    if connection.token_expired:
        refresh_access_token(connection)
    headers = {"Authorization": f"Bearer {connection.access_token}"}
    resp = requests.get(f"{API_BASE}{endpoint}", headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def fetch_user_profile(connection):
    return _api_get(connection, "/me")


def fetch_recap_data(connection):
    short_artists = _api_get(connection, "/me/top/artists", {"time_range": "short_term", "limit": 50})
    short_tracks = _api_get(connection, "/me/top/tracks", {"time_range": "short_term", "limit": 50})
    recent = _api_get(connection, "/me/player/recently-played", {"limit": 50})

    long_artists = {}
    try:
        la = _api_get(connection, "/me/top/artists", {"time_range": "long_term", "limit": 50})
        long_artists = {a["id"]: a for a in la.get("items", [])}
    except Exception:
        pass

    long_tracks = {}
    try:
        lt = _api_get(connection, "/me/top/tracks", {"time_range": "long_term", "limit": 50})
        long_tracks = {t["id"]: t for t in lt.get("items", [])}
    except Exception:
        pass

    return _compute_stats(short_artists, short_tracks, recent, long_artists, long_tracks)


def _compute_stats(short_artists_raw, short_tracks_raw, recent_raw, long_artists, long_tracks):
    artists = short_artists_raw.get("items", [])
    tracks = short_tracks_raw.get("items", [])
    recent = recent_raw.get("items", [])

    top_artists = []
    for i, a in enumerate(artists[:10]):
        top_artists.append({
            "name": a["name"],
            "id": a["id"],
            "genres": a.get("genres", [])[:3],
            "popularity": a.get("popularity", 50),
            "image": a["images"][0]["url"] if a.get("images") else "",
            "rank": i + 1,
        })

    top_tracks = []
    for i, t in enumerate(tracks[:10]):
        top_tracks.append({
            "name": t["name"],
            "id": t["id"],
            "artist": ", ".join(a["name"] for a in t["artists"]),
            "popularity": t.get("popularity", 50),
            "album": t.get("album", {}).get("name", ""),
            "image": t["album"]["images"][0]["url"] if t.get("album", {}).get("images") else "",
            "rank": i + 1,
            "release_date": t.get("album", {}).get("release_date", ""),
        })

    all_pops = [a.get("popularity", 50) for a in artists]
    avg_pop = sum(all_pops) / len(all_pops) if all_pops else 50
    obscurity_score = round(100 - avg_pop)
    if obscurity_score >= 75:
        obscurity_label = "Crate king"
    elif obscurity_score >= 55:
        obscurity_label = "Underground digger"
    elif obscurity_score >= 35:
        obscurity_label = "Indie explorer"
    else:
        obscurity_label = "Mainstream listener"

    genre_counter = Counter()
    for a in artists:
        for g in a.get("genres", []):
            genre_counter[g] += 1
    top_genres = [{"name": g, "count": c} for g, c in genre_counter.most_common(10)]

    hour_counts = [0] * 24
    dow_counts = [0] * 7  # Mon=0 .. Sun=6
    for item in recent:
        played = item.get("played_at", "")
        if played:
            try:
                dt = datetime.fromisoformat(played.replace("Z", "+00:00"))
                hour_counts[dt.hour] += 1
                dow_counts[dt.weekday()] += 1
            except (ValueError, IndexError):
                pass

    peak_hour = hour_counts.index(max(hour_counts)) if any(hour_counts) else 12
    max_hour = max(hour_counts) if any(hour_counts) else 1
    peak_dow = dow_counts.index(max(dow_counts)) if any(dow_counts) else 0
    dow_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    listening_clock = {
        "hours": hour_counts,
        "peak_hour": peak_hour,
        "peak_label": _format_hour(peak_hour),
        "max_count": max_hour,
        "dow": dow_counts,
        "peak_day": dow_names[peak_dow],
        "max_dow": max(dow_counts) if any(dow_counts) else 1,
    }

    deep_cut_count = sum(1 for t in tracks if t.get("popularity", 50) < 30)

    short_ids = {a["id"] for a in artists}
    long_ids = set(long_artists.keys())
    loyal_set = short_ids & long_ids
    loyalty_pct = round(len(loyal_set) / len(short_ids) * 100) if short_ids else 0

    loyal_names = []
    new_names = []
    for a in artists[:10]:
        if a["id"] in loyal_set:
            loyal_names.append(a["name"])
        else:
            new_names.append(a["name"])

    decade_counter = Counter()
    for t in tracks:
        rd = t.get("album", {}).get("release_date", "")
        if rd and len(rd) >= 4:
            try:
                year = int(rd[:4])
                decade = f"{(year // 10) * 10}s"
                decade_counter[decade] += 1
            except ValueError:
                pass
    decades = sorted(decade_counter.items(), key=lambda x: x[0])
    total_decade = sum(c for _, c in decades) or 1

    unique_albums = set()
    for t in tracks:
        album = t.get("album", {}).get("name", "")
        if album:
            unique_albums.add(album)
    album_diversity = len(unique_albums)

    recent_artists = set()
    for item in recent:
        for a in item.get("track", {}).get("artists", []):
            recent_artists.add(a["name"])
    recent_artist_count = len(recent_artists)

    return {
        "top_artists": top_artists,
        "top_tracks": top_tracks,
        "obscurity_score": obscurity_score,
        "obscurity_label": obscurity_label,
        "top_genres": top_genres,
        "listening_clock": listening_clock,
        "deep_cut_count": deep_cut_count,
        "total_tracks_analyzed": len(tracks),
        "loyalty": {
            "pct": loyalty_pct,
            "loyal_names": loyal_names[:5],
            "new_names": new_names[:5],
        },
        "decades": [{"decade": d, "count": c, "pct": round(c / total_decade * 100)} for d, c in decades],
        "album_diversity": album_diversity,
        "recent_artist_count": recent_artist_count,
    }


def _format_hour(h):
    if h == 0:
        return "12 AM"
    if h == 12:
        return "12 PM"
    if h < 12:
        return f"{h} AM"
    return f"{h - 12} PM"
