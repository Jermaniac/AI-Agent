import logging

from app.db.chroma import collection, model

logger = logging.getLogger(__name__)


class RagRepository:

    def __init__(
        self,
        collection=collection,
        model=model,
    ):
        self.collection = collection
        self.model = model

    def add(
        self,
        document_id: str,
        document: str,
    ) -> None:

        embedding = self.model.encode(document).tolist()

        self.collection.upsert(
            ids=[document_id],
            documents=[document],
            embeddings=[embedding],
        )

    def search(
        self,
        query: str,
        limit: int = 3,
    ) -> str:

        embedding = self.model.encode(query).tolist()

        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=limit,
        )

        documents = result.get("documents", [])

        if not documents:
            return ""

        return "\n".join(documents[0])
