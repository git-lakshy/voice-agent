"""Answer customer questions from knowledge/*.md, or admit we do not know.

Retrieve the closest entries, let the model answer from those only, then check
the answer in code: it must name a passage we gave it, and every number in it
must appear in that passage.
"""

import math
import re
import zlib
from functools import lru_cache

from langchain.embeddings import init_embeddings
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langsmith import traceable

from app import config, llm

STOP_WORDS = set("""a an the is are do does i you we my your for of to in on it what how will be can there
hai hain ka ki ke ko kya kaise se mein me aap main है हैं का की के को क्या कैसे से में आप पर""".split())


class LocalEmbeddings(Embeddings):
    """Hashed counts of words and letter groups, so it needs no key or download.

    It matches spelling, not meaning. That is enough for a short FAQ whose entries
    list the usual phrasings in each language. Set EMBEDDING_MODEL for more.
    """

    SIZE = 2048

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * self.SIZE
        for word in re.findall(r"[^\s?!.,|।]+", text.lower()):
            if word in STOP_WORDS:
                continue
            padded = f"<{word}>"
            pieces = [word, word] + [padded[i:i + 4] for i in range(len(padded) - 3)]
            for piece in pieces:
                vector[zlib.crc32(piece.encode()) % self.SIZE] += 1
        length = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / length for v in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]


@lru_cache(maxsize=1)
def store() -> InMemoryVectorStore:
    """One vector per phrasing of each question, so a short question matches a short text."""
    embeddings = init_embeddings(config.EMBEDDING_MODEL) if config.EMBEDDING_MODEL else LocalEmbeddings()
    documents = []
    for path in sorted((config.ROOT / "knowledge").glob("*.md")):
        for entry in path.read_text(encoding="utf-8").split("## ")[1:]:
            entry_id, questions, answer, hindi = entry.strip().split("\n")
            fields = {"id": entry_id, "answer": answer[3:], "hindi": hindi[7:]}
            for question in questions[3:].split("|"):
                documents.append(Document(question.strip(), metadata=fields))
    vectors = InMemoryVectorStore(embeddings)
    vectors.add_documents(documents)
    return vectors


@traceable(run_type="retriever")
def retrieve(question: str, k: int = 3) -> list[dict]:
    """The k best entries, each once, with its similarity score."""
    found = {}
    for document, score in store().similarity_search_with_score(question, k=20):
        found.setdefault(document.metadata["id"], {**document.metadata, "score": round(score, 3)})
    return list(found.values())[:k]


def _numbers(text: str) -> set[int]:
    return {int(number) for number in re.findall(r"\d+", text.replace(",", ""))}  # also reads २९९


def answer(question: str, language: str) -> dict:
    passages = retrieve(question)
    result = llm.answer_from(question, passages, language)
    source = next((p for p in passages if p["id"] == (result.source or "").strip("[] ")), None)
    grounded = bool(
        result.answerable and result.answer and source
        and _numbers(result.answer) <= _numbers(source["answer"])
    )
    return {"known": grounded, "answer": result.answer if grounded else None,
            "source": source["id"] if grounded else None}
