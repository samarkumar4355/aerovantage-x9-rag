import hashlib
import re
import sys
from functools import lru_cache
from pathlib import Path

import chromadb
from pypdf import PdfReader
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, HashingVectorizer

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "aerovantage_x9_drone_manual_50p.pdf"
vectorizer = HashingVectorizer(n_features=4096, alternate_sign=False)
numbers = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5"}


def words(text):
    result = []
    for word in re.findall(r"[a-z]+[0-9]*|\d+(?:\.\d+)?", text.lower()):
        word = numbers.get(word, word)
        if word not in ENGLISH_STOP_WORDS and word not in ("x9", "aerovantage"):
            result.append(word.removesuffix("s") if len(word) > 4 else word)
    return result


def embed(texts):
    cleaned = [" ".join(words(text)) for text in texts]
    return vectorizer.transform(cleaned).toarray().tolist()


def sentences(page):
    lines = page.extract_text().splitlines()
    body = []
    for line in lines[2:]:
        line = line.strip()
        if line.startswith("Page ") or line.startswith("==="):
            continue
        if line.startswith(("- ", "SECTION ", "Operational Compliance Note")):
            body.append("\n")
        body.append(line)
        if line.startswith("SECTION "):
            body.append("\n")
    return [s.strip(" -") for s in re.split(r"(?<=\.)\s+|\n", " ".join(body))
            if s.strip(" -")]


@lru_cache(maxsize=1)
def get_index():
    client = chromadb.PersistentClient(path=str(ROOT / "chroma"))
    version = hashlib.sha256(PDF.read_bytes()).hexdigest()[:16]
    db = client.get_or_create_collection("manual-v2-" + version, embedding_function=None)
    if db.count():
        return db

    chunks = []
    pages = []
    for page_number, page in enumerate(PdfReader(PDF).pages, start=1):
        parts = sentences(page)
        # Three sentences per chunk, with one shared across adjacent chunks.
        for start in range(0, len(parts), 2):
            chunks.append("\n".join(parts[start:start + 3]))
            pages.append({"page": page_number})
            if start + 3 >= len(parts):
                break
    db.add(ids=[str(i) for i in range(len(chunks))], documents=chunks,
           embeddings=embed(chunks), metadatas=pages)
    return db


def answer(question: str) -> dict:
    """Returns {"answer": <str>, "sources": [<page_or_chunk_id>, ...]}"""
    missing = {"answer": "[not found]", "sources": []}
    terms = set(words(question))
    if not terms:
        return missing

    hits = get_index().query(query_embeddings=embed([question]), n_results=8)
    best_score = 0
    result = missing
    # Extract a matching sentence verbatim so generation cannot add new facts.
    for chunk, meta in zip(hits["documents"][0], hits["metadatas"][0]):
        for sentence in chunk.splitlines():
            if not sentence.endswith("."):
                continue
            matches = len(terms.intersection(words(sentence)))
            score = matches / len(terms)
            if matches >= 2 and score >= 0.45 and score > best_score:
                best_score = score
                result = {"answer": sentence, "sources": [meta["page"]]}
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(answer(" ".join(sys.argv[1:])))
    else:
        for i, question in enumerate((ROOT / "questions.txt").read_text().splitlines(), 1):
            print(f"Q{i}. {question}")
            print(answer(question), end="\n\n")
