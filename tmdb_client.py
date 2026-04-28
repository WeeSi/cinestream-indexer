"""
Client TMDB avec gestion de rate-limit et retry automatique.
Récupère films, séries, leurs genres et détails enrichis.
"""
import time
import logging
from typing import Generator

import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from config import (
    TMDB_API_KEY, TMDB_BASE_URL, TMDB_LANGUAGE, TMDB_RATE_LIMIT_DELAY
)

log = logging.getLogger(__name__)

SESSION = requests.Session()
SESSION.params = {"api_key": TMDB_API_KEY, "language": TMDB_LANGUAGE}


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
    reraise=True,
)
def _get(path: str, **params) -> dict:
    resp = SESSION.get(f"{TMDB_BASE_URL}{path}", params=params, timeout=10)

    if resp.status_code == 429:
        retry_after = int(resp.headers.get("Retry-After", "5"))
        time.sleep(retry_after)
        resp = SESSION.get(f"{TMDB_BASE_URL}{path}", params=params, timeout=10)

    resp.raise_for_status()
    time.sleep(TMDB_RATE_LIMIT_DELAY)
    return resp.json()


def fetch_genres() -> dict[str, dict[int, str]]:
    movie_genres = {g["id"]: g["name"] for g in _get("/genre/movie/list")["genres"]}
    tv_genres = {g["id"]: g["name"] for g in _get("/genre/tv/list")["genres"]}
    return {"movie": movie_genres, "tv": tv_genres}


def iter_discover(media_type: str, max_pages: int, sort_by: str = "popularity.desc", extra_params: dict | None = None):
    params = {"sort_by": sort_by, "vote_count.gte": 50, **(extra_params or {})}
    page = 1

    while page <= max_pages:
        data = _get(f"/discover/{media_type}", page=page, **params)
        results = data.get("results", [])

        if not results:
            break

        for item in results:
            item["_media_type"] = media_type
            yield item

        if page >= data.get("total_pages", 1):
            break

        page += 1


def fetch_movie_pages(max_pages: int):
    yield from iter_discover("movie", max_pages)


def fetch_tv_pages(max_pages: int):
    yield from iter_discover("tv", max_pages)


def fetch_detail(media_type: str, media_id: int):
    try:
        return _get(f"/{media_type}/{media_id}", append_to_response="credits")
    except requests.HTTPError:
        return None
