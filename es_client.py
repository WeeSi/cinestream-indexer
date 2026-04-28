import logging
from elasticsearch import Elasticsearch, helpers

from config import ES_URL, ES_API_KEY, ES_INDEX_EMBEDDINGS, ES_INDEX_MEDIA, EMBEDDING_DIMS

log = logging.getLogger(__name__)


def get_client():
    kwargs = {"hosts": [ES_URL]}

    if ES_API_KEY:
        kwargs["api_key"] = ES_API_KEY
    else:
        kwargs["verify_certs"] = False

    es = Elasticsearch(**kwargs)

    if not es.ping():
        raise ConnectionError("Elasticsearch injoignable")

    return es


def bulk_index(es, docs, index):
    actions = [
        {
            "_index": index,
            "_id": d["_id"],
            "_source": {k: v for k, v in d.items() if k != "_id"},
        }
        for d in docs
    ]

    result = helpers.bulk(es, actions, raise_on_error=False)

    return result

def setup_indices(es):
    """
    Crée les index Elasticsearch si inexistants.
    Version simplifiée (sans mapping complexe pour éviter crash).
    """

    embeddings_index = "cs_embeddings"
    media_index = "cs_media"

    if not es.indices.exists(index=embeddings_index):
        es.indices.create(index=embeddings_index)
        print(f"Index créé: {embeddings_index}")

    if not es.indices.exists(index=media_index):
        es.indices.create(index=media_index)
        print(f"Index créé: {media_index}")