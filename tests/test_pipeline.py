from ai_models.bot_detector import CoordinationDetector
from ai_models.text_analyzer import TextAnalyzer
from data_pipeline.preprocessing import detect_language, extract_hashtags, preprocess_text


def test_preprocess_detects_indic_language_and_hashtags():
    text = "यह खबर तुरंत शेयर करो #ElectionWatch https://example.com"
    assert detect_language(text) == "hi"
    assert extract_hashtags(text) == ["electionwatch"]
    assert "URL" in preprocess_text(text)


def test_text_analyzer_flags_loaded_language():
    result = TextAnalyzer().analyze("देशद्रोही साजिश! share now", "hi")
    assert result["propaganda_score"] > 0.5
    assert "loaded_language" in result["labels"]


def test_coordination_detector_returns_campaigns():
    posts = [
        {"id": "1", "external_id": "1", "author_id": "a", "text": "share this viral claim #x", "hashtags": ["x"], "created_at": "2026-04-29T10:00:00+00:00"},
        {"id": "2", "external_id": "2", "author_id": "b", "text": "share this viral claim #x", "hashtags": ["x"], "created_at": "2026-04-29T10:02:00+00:00"},
        {"id": "3", "external_id": "3", "author_id": "c", "text": "share this viral claim #x", "hashtags": ["x"], "created_at": "2026-04-29T10:04:00+00:00"},
    ]
    campaigns = CoordinationDetector().detect_campaigns(posts)
    assert campaigns
    assert campaigns[0]["risk_score"] > 0.35
