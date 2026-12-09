"""Read the video ID out of the different kinds of YouTube links people paste."""
import re
from urllib.parse import parse_qs, urlparse

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

WATCH_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
SHORT_HOSTS = {"youtu.be", "www.youtu.be"}
PATH_PREFIXES = ("shorts", "embed", "live", "v")


def youtube_id(url):
    """Return the 11-character video ID, or None if this isn't a YouTube video link.

    Works with:
      https://www.youtube.com/watch?v=ID   (and m.youtube.com)
      https://youtu.be/ID
      https://www.youtube.com/shorts/ID
      https://www.youtube.com/embed/ID
      https://www.youtube.com/live/ID
    Extra bits such as &t=30s or ?si=... are ignored.
    """
    url = (url or "").strip()
    if not url:
        return None
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.hostname or "").lower()
    parts = [p for p in parsed.path.split("/") if p]

    candidate = None
    if host in SHORT_HOSTS and parts:
        candidate = parts[0]
    elif host in WATCH_HOSTS:
        if parts == ["watch"]:
            candidate = parse_qs(parsed.query).get("v", [None])[0]
        elif len(parts) >= 2 and parts[0] in PATH_PREFIXES:
            candidate = parts[1]

    if candidate and VIDEO_ID.match(candidate):
        return candidate
    return None
