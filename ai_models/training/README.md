# Model Training

## IndicBERT Propaganda Classifier

```powershell
pip install -r backend/requirements-ai.txt
python ai_models/training/fine_tune_indicbert.py --train data/train.csv --output ai_models/checkpoints/indicbert-propaganda
```

CSV format:

```csv
text,label
"Breaking claim text",propaganda
"Neutral report text",neutral
```

Then set:

```text
INDICBERT_MODEL_PATH=ai_models/checkpoints/indicbert-propaganda
LOAD_AI_MODELS=true
```

## IndicSBERT Embeddings

```powershell
python ai_models/training/build_indicsbert_index.py --input data/posts.csv --output ai_models/checkpoints/indicsbert_embeddings.npz
```

Use the same sentence-transformer model path in:

```text
INDICSBERT_MODEL_PATH=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```
