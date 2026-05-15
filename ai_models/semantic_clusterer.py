from collections import defaultdict

import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover
    SentenceTransformer = None


class SemanticClusterer:
    """IndicSBERT-style semantic clustering with TF-IDF fallback."""

    def __init__(self, model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", load_model=False):
        self.model = None
        if load_model and SentenceTransformer:
            try:
                self.model = SentenceTransformer(model_name)
            except Exception:
                self.model = None

    def embeddings(self, texts):
        if not texts:
            return np.array([])
        if self.model:
            return self.model.encode(texts, normalize_embeddings=True)
        vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
        return vectorizer.fit_transform(texts).toarray()

    def cluster(self, posts, eps=0.38, min_samples=2):
        texts = [p.get("text", "") for p in posts]
        if len(texts) < 2:
            return []
        vectors = self.embeddings(texts)
        labels = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine").fit_predict(vectors)
        groups = defaultdict(list)
        for label, post in zip(labels, posts):
            if label >= 0:
                groups[int(label)].append(post)
        if not groups:
            similarity_matrix = cosine_similarity(vectors)
            used = set()
            fallback_id = 0
            for idx, post in enumerate(posts):
                if idx in used:
                    continue
                group = [post]
                used.add(idx)
                for other_idx in range(idx + 1, len(posts)):
                    if other_idx not in used and similarity_matrix[idx][other_idx] >= 0.72:
                        group.append(posts[other_idx])
                        used.add(other_idx)
                if len(group) >= min_samples:
                    groups[fallback_id] = group
                    fallback_id += 1
        return [{"cluster_id": label, "posts": rows} for label, rows in groups.items()]

    def similarity(self, text_a, text_b):
        vectors = self.embeddings([text_a, text_b])
        return float(cosine_similarity([vectors[0]], [vectors[1]])[0][0])
