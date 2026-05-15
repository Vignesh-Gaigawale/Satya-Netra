import re
from datetime import datetime, timezone


LANGUAGE_HINTS = {
    "hi": re.compile(r"[\u0900-\u097F]"),
    "bn": re.compile(r"[\u0980-\u09FF]"),
    "ta": re.compile(r"[\u0B80-\u0BFF]"),
    "mr": re.compile(r"[\u0900-\u097F].*(आहे|मराठी|छत्रपती)"),
}


def preprocess_text(text):
    text = text or ""
    text = re.sub(r"https?://\S+", " URL ", text)
    text = re.sub(r"@\w+", " USER ", text)
    text = re.sub(r"#(\w+)", r" \1 ", text)
    text = re.sub(r"[\U00010000-\U0010ffff]", " EMOJI ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def detect_language(text):
    for code, pattern in LANGUAGE_HINTS.items():
        if pattern.search(text or ""):
            return code
    return "en"


def extract_hashtags(text):
    return [tag.lower() for tag in re.findall(r"#([\w\u0900-\u097F\u0980-\u09FF\u0B80-\u0BFF]+)", text or "")]


def parse_created_at(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return datetime.now(timezone.utc)
    return datetime.now(timezone.utc)


def preprocess_post(post):
    raw_text = post.get("text") or post.get("caption") or ""
    return {
        **post,
        "text": preprocess_text(raw_text),
        "language": post.get("language") or detect_language(raw_text),
        "hashtags": post.get("hashtags") or extract_hashtags(raw_text),
        "created_at": parse_created_at(post.get("created_at")),
    }
