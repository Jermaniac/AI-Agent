import json
from pathlib import Path
from uuid import uuid4

from app.repositories.rag_repository import RagRepository


class RagService:

    def __init__(self):
        self.repository = RagRepository()

    def seed(self):
        file = (
            Path(__file__).parent.parent
            / "data"
            / "rag_documents.json"
        )

        with open(file, encoding="utf-8") as f:
            docs = json.load(f)

        for doc in docs:
            self.repository.add(
                document_id=str(uuid4()),
                document=doc["text"],
            )

    def search(self, question):
        return self.repository.search(question)