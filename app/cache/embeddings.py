import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class Similarity:
    def __init__(self):
        self.model = None
        if Path("models/embedding").is_dir():
            try:
                from sentence_transformers import SentenceTransformer

                self.model = SentenceTransformer(
                    "models/embedding", device="cpu", local_files_only=True, trust_remote_code=False
                )
            except (ImportError, OSError, ValueError):
                pass
        self.method = "sentence-transformers" if self.model is not None else "tf-idf"

    def scores(self, prompt, others):
        texts = [prompt, *others]
        if self.model is not None:
            v = self.model.encode(texts, show_progress_bar=False)
        else:
            v = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(texts)
        return cosine_similarity(v[:1], v[1:])[0]


def signature(s):
    # Preserve numbers, order, names, operators and negation. Permit limited introductory paraphrases.
    s = re.sub(
        r"^(?:please )?(?:what is |define |explain (?:the meaning of )?|describe |tell me about )",
        "",
        s.strip(),
        flags=re.I,
    )
    return s.rstrip("?. ").strip()
