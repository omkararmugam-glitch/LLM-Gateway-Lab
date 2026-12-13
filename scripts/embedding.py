"""Explicit optional model download. Never imported by the gateway."""

if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer

    SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu").save(
        "models/embedding"
    )
