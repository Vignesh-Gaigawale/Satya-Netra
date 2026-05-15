import math
import re

try:
    from transformers import pipeline
except Exception:  # pragma: no cover
    pipeline = None


PROPAGANDA_TERMS = {
    "anti-national": 0.18,
    "\u0926\u0947\u0936\u0926\u094d\u0930\u094b\u0939\u0940": 0.22,
    "\u0917\u0926\u094d\u0926\u093e\u0930": 0.20,
    "fake": 0.11,
    "boycott": 0.12,
    "urgent": 0.08,
    "breaking": 0.06,
    "share now": 0.18,
    "\u0938\u093e\u091c\u093f\u0936": 0.17,
    "\u0937\u0921\u094d\u092f\u0902\u0924\u094d\u0930": 0.17,
    "\u0bb5\u0ba4\u0ba8\u0bcd\u0ba4\u0bbf": 0.16,
    "\u09ac\u09be\u0982\u09b2\u09be": 0.02,
}


class TextAnalyzer:
    """IndicBERT-compatible analyzer with a deterministic fallback."""

    def __init__(self, model_name="ai4bharat/indic-bert", load_model=False):
        self.model_name = model_name
        self.classifier = None
        if load_model and pipeline:
            try:
                self.classifier = pipeline("text-classification", model=model_name, tokenizer=model_name)
            except Exception:
                self.classifier = None

    def analyze(self, text, language="unknown"):
        text = text or ""
        if self.classifier:
            output = self.classifier(text[:512])[0]
            score = float(output.get("score", 0))
            labels = [output.get("label", "propaganda")]
            return {
                "propaganda_score": round(score, 4),
                "labels": labels,
                "explanation": {"model": self.model_name, "top_label": labels[0], "mode": "fine_tuned"},
            }

        lowered = text.lower()
        matched = {term: weight for term, weight in PROPAGANDA_TERMS.items() if term.lower() in lowered}
        punctuation_boost = min(text.count("!") * 0.025, 0.12)
        virality_boost = 0.14 if re.search(r"\b(share|forward|viral|\u092b\u0948\u0932\u093e\u0913|\u0936\u0947\u092f\u0930)\b", lowered) else 0
        all_caps_boost = 0.08 if sum(1 for c in text if c.isupper()) > max(8, len(text) * 0.2) else 0
        base = 0.18 + sum(matched.values()) + punctuation_boost + virality_boost + all_caps_boost
        score = 1 / (1 + math.exp(-4 * (base - 0.45)))
        labels = []
        if score >= 0.7:
            labels.append("high_propaganda_risk")
        if virality_boost:
            labels.append("amplification_call")
        if matched:
            labels.append("loaded_language")
        if not labels:
            labels.append("low_risk")
        return {
            "propaganda_score": round(score, 4),
            "labels": labels,
            "explanation": {
                "model": "IndicBERT-ready heuristic fallback",
                "mode": "fallback",
                "matched_terms": list(matched.keys()),
                "signals": {
                    "punctuation_boost": punctuation_boost,
                    "virality_boost": virality_boost,
                    "all_caps_boost": all_caps_boost,
                },
            },
        }
