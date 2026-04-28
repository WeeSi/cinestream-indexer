"""
Centralise toute la configuration du script d'indexation.
Chargée depuis .env ou les variables d'environnement.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# TMDB
TMDB_API_KEY: str = os.environ["TMDB_API_KEY"]
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_LANGUAGE = "fr-FR"
TMDB_RATE_LIMIT_DELAY = 0.26

# Elasticsearch
ES_URL: str = os.getenv("ES_URL", "http://localhost:9200")
ES_API_KEY: str | None = os.getenv("ES_API_KEY")

ES_INDEX_EMBEDDINGS = "cs_embeddings"
ES_INDEX_MEDIA      = "cs_media"

# Modèle embedding
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIMS  = 384
EMBEDDING_BATCH = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

# Volume
MOVIE_PAGES = int(os.getenv("MOVIE_PAGES", "250"))
TV_PAGES    = int(os.getenv("TV_PAGES", "100"))
BULK_SIZE   = int(os.getenv("BULK_SIZE", "50"))

# Checkpoint
CHECKPOINT_FILE = "checkpoint.json"
