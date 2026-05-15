from io import BytesIO

import requests
from PIL import Image, ImageStat

try:
    import pytesseract
except Exception:  # pragma: no cover
    pytesseract = None

from data_pipeline.preprocessing import preprocess_text


class MemeAnalyzer:
    def __init__(self, text_analyzer, tesseract_languages="eng+hin+ben+tam+mar"):
        self.text_analyzer = text_analyzer
        self.tesseract_languages = tesseract_languages

    def analyze(self, image_path=None, image_url=None, caption=""):
        image = self._load_image(image_path=image_path, image_url=image_url)
        ocr_text = self._extract_text(image)
        combined = preprocess_text(f"{caption} {ocr_text}".strip())
        text_result = self.text_analyzer.analyze(combined)
        image_features = self._image_features(image)
        visual_risk = self._visual_risk(combined, image_features)
        risk_score = min(1.0, round((text_result["propaganda_score"] * 0.72) + visual_risk, 4))
        return {
            "ocrText": ocr_text,
            "caption": caption,
            "combinedText": combined,
            "propagandaScore": text_result["propaganda_score"],
            "riskScore": risk_score,
            "labels": ["meme_analysis", *text_result["labels"]],
            "imageFeatures": image_features,
            "explanation": {
                **text_result["explanation"],
                "fusion": "OCR text, caption, and basic visual signals analyzed together.",
                "ocrLanguages": self.tesseract_languages,
            },
        }

    def _load_image(self, image_path=None, image_url=None):
        try:
            if image_path:
                return Image.open(image_path).convert("RGB")
            if image_url:
                response = requests.get(image_url, timeout=10)
                response.raise_for_status()
                return Image.open(BytesIO(response.content)).convert("RGB")
        except Exception:
            return None
        return None

    def _extract_text(self, image):
        if not image or not pytesseract:
            return ""
        try:
            return pytesseract.image_to_string(image, lang=self.tesseract_languages).strip()
        except Exception:
            return ""

    def _image_features(self, image):
        if not image:
            return {"available": False}
        width, height = image.size
        gray = image.convert("L")
        stats = ImageStat.Stat(gray)
        brightness = stats.mean[0] / 255
        contrast = stats.stddev[0] / 128
        return {
            "available": True,
            "width": width,
            "height": height,
            "brightness": round(brightness, 4),
            "contrast": round(min(contrast, 1.0), 4),
            "textHeavyPrior": round(min(1.0, contrast * 0.35 + (1 - abs(0.5 - brightness)) * 0.15), 4),
        }

    def _visual_risk(self, combined, features):
        loaded_terms = ["boycott", "fake", "\u0926\u0947\u0936\u0926\u094d\u0930\u094b\u0939\u0940", "\u0917\u0926\u094d\u0926\u093e\u0930"]
        text_prior = 0.18 if any(term in combined.lower() for term in loaded_terms) else 0.04
        image_prior = features.get("textHeavyPrior", 0) * 0.08 if features.get("available") else 0
        return round(text_prior + image_prior, 4)
