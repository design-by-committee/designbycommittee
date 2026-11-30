"""The Noun Project API (https://api.thenounproject.com/), for finding icons from the icon chooser.

Requests are signed with OAuth 1.0a using the API key and secret in the NOUN_PROJECT_KEY and NOUN_PROJECT_SECRET
settings (environment variables). They're made by the server, so the key never reaches the browser.

- search(query) lists icons for the chooser: id, name, creator and a thumbnail (a PNG URL that expires within the
  hour, so results are cached for 30 minutes).
- download_svg(icon_id) fetches one icon's SVG, which the chooser saves into the icon library (pages.Icon) once, so
  using an icon again costs no API call.
"""

import base64
import hashlib
import hmac
import logging
import secrets
import time
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

API = "https://api.thenounproject.com"
TIMEOUT = 10  # seconds
CACHE_SECONDS = 30 * 60  # thumbnail URLs expire within an hour


class NounProjectError(Exception):
    """The API couldn't be reached or refused the request; the message says why, for the editor."""


def is_configured():
    return bool(getattr(settings, "NOUN_PROJECT_KEY", "") and getattr(settings, "NOUN_PROJECT_SECRET", ""))


def _encode(value):
    return quote(str(value), safe="~-._")


def _authorization(method, url, params):
    """The OAuth 1.0a (HMAC-SHA1, no token) Authorization header for a request."""
    oauth = {
        "oauth_consumer_key": settings.NOUN_PROJECT_KEY,
        "oauth_nonce": secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_version": "1.0",
    }
    pairs = sorted((_encode(key), _encode(value)) for key, value in {**params, **oauth}.items())
    base = "&".join([method, _encode(url), _encode("&".join(f"{key}={value}" for key, value in pairs))])
    key = f"{_encode(settings.NOUN_PROJECT_SECRET)}&"
    oauth["oauth_signature"] = base64.b64encode(hmac.new(key.encode(), base.encode(), hashlib.sha1).digest()).decode()
    return "OAuth " + ", ".join(f'{_encode(key)}="{_encode(value)}"' for key, value in sorted(oauth.items()))


def _get(path, params):
    if not is_configured():
        raise NounProjectError("The Noun Project isn’t set up: NOUN_PROJECT_KEY and NOUN_PROJECT_SECRET are missing.")
    url = API + path
    params = {key: str(value) for key, value in params.items()}
    try:
        response = requests.get(
            url, params=params, headers={"Authorization": _authorization("GET", url, params)}, timeout=TIMEOUT
        )
    except requests.RequestException as error:
        logger.warning("Noun Project request failed: %s", error)
        raise NounProjectError("The Noun Project didn’t answer. Try again in a moment.") from error
    if response.status_code == 429:
        raise NounProjectError("The Noun Project’s usage limit has been reached for now. Try again later.")
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        logger.warning("Noun Project returned %s for %s: %s", response.status_code, path, response.text[:300])
        raise NounProjectError(f"The Noun Project refused the request ({response.status_code}).")
    return response.json()


def search(query, limit=30, style="line"):
    """Icons matching `query`: [{"id", "name", "creator", "thumbnail"}], at most `limit`, cached for 30 minutes."""
    query = " ".join(str(query or "").split())[:100]
    if len(query) < 2:
        return []
    cache_key = "noun-project:" + hashlib.sha256(f"{query}|{limit}|{style}".encode()).hexdigest()
    found = cache.get(cache_key)
    if found is None:
        params = {"query": query, "limit": limit, "thumbnail_size": 84}
        if style:
            params["styles"] = style
        data = _get("/v2/icon", params) or {}
        found = [
            {
                "id": str(icon.get("id")),
                "name": icon.get("term") or query,
                "creator": (icon.get("creator") or {}).get("name", ""),
                "thumbnail": icon.get("thumbnail_url", ""),
            }
            for icon in data.get("icons", [])
            if icon.get("id") and icon.get("thumbnail_url")
        ]
        cache.set(cache_key, found, CACHE_SECONDS)
    return found


def download_svg(icon_id):
    """The SVG of icon `icon_id`, as text."""
    data = _get(f"/v2/icon/{quote(str(icon_id), safe='')}/download", {"filetype": "svg", "color": "000000"})
    if not data or not data.get("base64_encoded_file"):
        raise NounProjectError("The Noun Project didn’t send this icon’s SVG.")
    return base64.b64decode(data["base64_encoded_file"]).decode("utf-8")
