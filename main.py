import logging

from tmdb_client import fetch_genres, fetch_movie_pages, fetch_tv_pages, fetch_detail
from es_client import get_client, setup_indices, bulk_index
from embedder import encode_texts
from checkpoint import Checkpoint

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


BATCH_SIZE = 50


def build_doc(item, vector):
    return {
        "_id": f"{item['_media_type']}_{item['id']}",
        "media_id": item["id"],
        "media_type": item["_media_type"],
        "title": item.get("title") or item.get("name"),
        "overview": item.get("overview"),
        "vote_average": item.get("vote_average"),
        "vote_count": item.get("vote_count"),
        "popularity": item.get("popularity"),
        "poster_path": f"https://image.tmdb.org/t/p/w500{item.get('poster_path')}",      
        "backdrop_path":f"https://image.tmdb.org/t/p/w500{item.get('backdrop_path')}",   
        "vector": vector,
    }


def process(media_type, fetch_fn, es, checkpoint):
    page = (
        checkpoint.movies_start_page
        if media_type == "movies"
        else checkpoint.tv_start_page
    )

    batch = []

    log.info(f"▶️ Start {media_type} from page {page}")

    for item in fetch_fn(page):

        detail = fetch_detail(item["_media_type"], item["id"])

        text = f"{item.get('title') or item.get('name')} {item.get('overview','')}"
        vector = encode_texts([text])[0]

        batch.append(build_doc(item, vector))

        if len(batch) >= BATCH_SIZE:
            success, errors = bulk_index(es, batch, "cs_embeddings")

            checkpoint.update(
                media_type,
                page,
                success,
                errors
            )

            batch = []

    # flush final batch
    if batch:
        success, errors = bulk_index(es, batch, "cs_embeddings")

        checkpoint.update(
            media_type,
            page,
            success,
            errors
        )


def main():
    es = get_client()
    setup_indices(es)

    checkpoint = Checkpoint()

    fetch_genres()

    log.info("🎬 Starting MOVIES indexation")
    process("movies", fetch_movie_pages, es, checkpoint)

    log.info("📺 Starting TV indexation")
    process("tv", fetch_tv_pages, es, checkpoint)

    log.info("✅ DONE - Indexation complete")


if __name__ == "__main__":
    main()
