"""
Système de checkpoint JSON pour reprise d'indexation TMDB → Elasticsearch.
Sauvegarde l'état pour reprendre sans tout recommencer.
"""

import json
import logging
from pathlib import Path
from datetime import datetime

from config import CHECKPOINT_FILE

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# État initial
# ─────────────────────────────────────────────────────────────────────────────

def default_state():
    return {
        "version": 1,
        "started_at": datetime.utcnow().isoformat(),
        "last_updated": None,

        "movies": {
            "last_page_done": 0,
            "total_indexed": 0,
            "total_errors": 0,
            "done": False,
        },

        "tv": {
            "last_page_done": 0,
            "total_indexed": 0,
            "total_errors": 0,
            "done": False,
        },

        "total_indexed": 0,
        "total_errors": 0,
    }


class Checkpoint:
    def __init__(self, path: str = CHECKPOINT_FILE):
        self.path = Path(path)
        self.state = self._load()

    # ─────────────────────────────────────────────────────────────────────────

    def _load(self) -> dict:
        if not self.path.exists():
            log.info("Aucun checkpoint trouvé → démarrage à zéro")
            return default_state()

        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
            log.info(f"Checkpoint chargé : {self.path}")

            m = state.get("movies", {})
            t = state.get("tv", {})

            log.info(f"  Movies : page {m.get('last_page_done', 0)} | {m.get('total_indexed', 0)} indexés")
            log.info(f"  TV     : page {t.get('last_page_done', 0)} | {t.get('total_indexed', 0)} indexés")

            return state

        except Exception as e:
            log.warning(f"Checkpoint corrompu → reset ({e})")
            return default_state()

    # ─────────────────────────────────────────────────────────────────────────

    def save(self) -> None:
        self.state["last_updated"] = datetime.utcnow().isoformat()
        self.path.write_text(
            json.dumps(self.state, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    # ─────────────────────────────────────────────────────────────────────────

    def update(
        self,
        media_type: str,   # "movies" ou "tv"
        page_done: int,
        indexed: int,
        errors: int,
    ) -> None:
        section = self.state[media_type]

        section["last_page_done"] = page_done
        section["total_indexed"] += indexed
        section["total_errors"] += errors

        self.state["total_indexed"] += indexed
        self.state["total_errors"] += errors

        self.save()

    # ─────────────────────────────────────────────────────────────────────────

    def mark_done(self, media_type: str) -> None:
        self.state[media_type]["done"] = True
        self.save()

    # ─────────────────────────────────────────────────────────────────────────

    @property
    def movies_start_page(self) -> int:
        return self.state["movies"]["last_page_done"] + 1

    @property
    def tv_start_page(self) -> int:
        return self.state["tv"]["last_page_done"] + 1

    @property
    def movies_done(self) -> bool:
        return self.state["movies"]["done"]

    @property
    def tv_done(self) -> bool:
        return self.state["tv"]["done"]

    # ─────────────────────────────────────────────────────────────────────────

    def reset(self) -> None:
        """Reset complet du checkpoint."""
        if self.path.exists():
            self.path.unlink()

        self.state = default_state()
        self.save()
        log.info("Checkpoint réinitialisé")

    # ─────────────────────────────────────────────────────────────────────────

    def summary(self) -> str:
        m = self.state["movies"]
        t = self.state["tv"]

        return (
            f"Movies : {m['total_indexed']} indexés, {m['total_errors']} erreurs (page {m['last_page_done']})\n"
            f"TV     : {t['total_indexed']} indexés, {t['total_errors']} erreurs (page {t['last_page_done']})\n"
            f"TOTAL  : {self.state['total_indexed']} docs"
        )
