"""Build a local IndicSBERT embedding index for campaign clustering experiments."""

import argparse
import json

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="CSV with a text column")
    parser.add_argument("--output", default="ai_models/checkpoints/indicsbert_embeddings.npz")
    parser.add_argument("--model", default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    texts = frame["text"].fillna("").tolist()
    model = SentenceTransformer(args.model)
    embeddings = model.encode(texts, normalize_embeddings=True, batch_size=64, show_progress_bar=True)
    np.savez_compressed(args.output, embeddings=embeddings, texts=np.array(texts, dtype=object))
    with open(args.output + ".meta.json", "w", encoding="utf-8") as handle:
        json.dump({"model": args.model, "count": len(texts)}, handle, indent=2)
    print(f"Saved {len(texts)} embeddings to {args.output}")


if __name__ == "__main__":
    main()
