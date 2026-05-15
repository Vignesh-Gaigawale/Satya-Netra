"""Fine-tune IndicBERT for propaganda detection.

Input CSV columns:
  text,label

Example:
  python ai_models/training/fine_tune_indicbert.py --train data/train.csv --output ai_models/checkpoints/indicbert-propaganda
"""

import argparse

import pandas as pd
from datasets import Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", required=True)
    parser.add_argument("--output", default="ai_models/checkpoints/indicbert-propaganda")
    parser.add_argument("--base-model", default="ai4bharat/indic-bert")
    parser.add_argument("--epochs", type=int, default=3)
    args = parser.parse_args()

    frame = pd.read_csv(args.train)
    labels = sorted(frame["label"].unique())
    label_to_id = {label: idx for idx, label in enumerate(labels)}
    frame["label"] = frame["label"].map(label_to_id)

    dataset = Dataset.from_pandas(frame[["text", "label"]]).train_test_split(test_size=0.15, seed=42)
    tokenizer = AutoTokenizer.from_pretrained(args.base_model)

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, padding="max_length", max_length=256)

    encoded = dataset.map(tokenize, batched=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=len(labels),
        id2label={idx: label for label, idx in label_to_id.items()},
        label2id=label_to_id,
    )

    training_args = TrainingArguments(
        output_dir=args.output,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        learning_rate=2e-5,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        num_train_epochs=args.epochs,
        weight_decay=0.01,
        load_best_model_at_end=True,
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=encoded["train"],
        eval_dataset=encoded["test"],
        tokenizer=tokenizer,
    )
    trainer.train()
    trainer.save_model(args.output)
    tokenizer.save_pretrained(args.output)
    print(f"Saved IndicBERT propaganda model to {args.output}")


if __name__ == "__main__":
    main()
