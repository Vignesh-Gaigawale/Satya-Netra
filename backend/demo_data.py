from datetime import datetime, timedelta, timezone

from ai_models.bot_detector import CoordinationDetector
from ai_models.text_analyzer import TextAnalyzer
from data_pipeline.preprocessing import preprocess_post

from .extensions import db
from .models import Alert, AnalysisResult, Campaign, SocialPost


def seed_demo_data(text_analyzer=None, coordination_detector=None):
    text_analyzer = text_analyzer or TextAnalyzer()
    coordination_detector = coordination_detector or CoordinationDetector()
    posts = _demo_posts()
    stored = 0

    for item in posts:
        existing = SocialPost.query.filter_by(platform=item["platform"], external_id=item["external_id"]).first()
        if existing:
            continue
        normalized = preprocess_post(item)
        post = SocialPost(
            platform=item["platform"],
            external_id=item["external_id"],
            author_id=item["author_id"],
            author_name=item["author_name"],
            text=normalized["text"],
            language=normalized["language"],
            hashtags=normalized["hashtags"],
            media_url=item.get("media_url", ""),
            raw=item,
            created_at=normalized["created_at"],
        )
        db.session.add(post)
        db.session.flush()

        result = text_analyzer.analyze(normalized["text"], normalized["language"])
        bot_probability = coordination_detector.estimate_bot_probability([normalized])
        risk_score = round((result["propaganda_score"] * 0.65) + (bot_probability * 0.35), 4)
        db.session.add(
            AnalysisResult(
                post_id=post.id,
                text=normalized["text"],
                propaganda_score=result["propaganda_score"],
                bot_probability=bot_probability,
                risk_score=risk_score,
                language=normalized["language"],
                labels=result["labels"],
                explanation=result["explanation"],
            )
        )
        stored += 1

    campaigns = coordination_detector.detect_campaigns([preprocess_post(item) for item in posts])
    for campaign in campaigns:
        if not Campaign.query.filter_by(name=campaign["name"]).first():
            db.session.add(Campaign(**campaign))

    _seed_alerts()
    db.session.commit()
    return {
        "storedPosts": stored,
        "totalPosts": SocialPost.query.count(),
        "totalAlerts": Alert.query.count(),
        "totalCampaigns": Campaign.query.count(),
    }


def _seed_alerts():
    alerts = [
        ("High-risk election rumor burst", "high", "Near-duplicate Hindi posts are spreading quickly with #ElectionWatch and #Viral."),
        ("Coordinated hashtag amplification", "high", "Multiple accounts posted similar claims inside a 30-minute window."),
        ("Meme OCR risk signal", "medium", "A shared meme caption contains boycott and fake-news framing."),
        ("Bot-like account behavior", "medium", "Repeated posting cadence and hashtag overlap detected across new accounts."),
        ("Cross-platform narrative drift", "low", "Related claims appeared on Twitter and Instagram demo streams."),
    ]
    for title, severity, message in alerts:
        if not Alert.query.filter_by(title=title).first():
            db.session.add(Alert(title=title, severity=severity, message=message))


def _demo_posts():
    now = datetime.now(timezone.utc)
    texts = [
        "\u0924\u0941\u0930\u0902\u0924 \u0936\u0947\u092f\u0930 \u0915\u0930\u094b! \u092f\u0939 \u091a\u0941\u0928\u093e\u0935 \u0915\u0940 \u0938\u092c\u0938\u0947 \u092c\u0921\u093c\u0940 \u0916\u092c\u0930 \u0939\u0948 #ElectionWatch #Viral",
        "\u092e\u0940\u0921\u093f\u092f\u093e \u091b\u0941\u092a\u093e \u0930\u0939\u0940 \u0939\u0948, \u0905\u092d\u0940 \u092b\u0948\u0932\u093e\u0913 #ElectionWatch #Viral",
        "\u0917\u0926\u094d\u0926\u093e\u0930\u094b\u0902 \u0915\u0940 \u0938\u093e\u091c\u093f\u0936 \u092c\u0947\u0928\u0915\u093e\u092c! #ElectionWatch #Breaking",
        "Fake video spreading panic in Mumbai, verify before sharing #FactCheck #Mumbai",
        "\u09ac\u09be\u0982\u09b2\u09be \u09b8\u0982\u09ac\u09be\u09a6 \u09a8\u09bf\u09df\u09c7 \u0997\u09c1\u099c\u09ac \u099b\u09dc\u09be\u099a\u09cd\u099b\u09c7 #Kolkata #FactCheck",
        "\u0b85\u0bb5\u0b9a\u0bb0\u0bae\u0bcd \u0b87\u0ba8\u0bcd\u0ba4 \u0b9a\u0bc6\u0baf\u0bcd\u0ba4\u0bbf\u0baf\u0bc8 \u0baa\u0b95\u0bbf\u0bb0\u0bb5\u0bc1\u0bae\u0bcd #TamilNadu #Alert",
        "Boycott call amplified by newly created accounts #Boycott #Trend",
        "Neutral fact-check: official sources have not confirmed the claim #FactCheck",
        "\u092f\u0939 \u0935\u0940\u0921\u093f\u092f\u094b \u092a\u0941\u0930\u093e\u0928\u093e \u0939\u0948, \u0928\u0908 \u0918\u091f\u0928\u093e \u0928\u0939\u0940\u0902 #FactCheck #Mumbai",
        "Same caption posted across accounts in two minutes #Trend #Coordinated",
        "Same caption posted across accounts in two minutes #Trend #Coordinated",
        "Same caption posted across accounts in two minutes #Trend #Coordinated",
    ]
    platforms = ["twitter", "twitter", "twitter", "instagram", "twitter", "instagram", "twitter", "news", "blogs", "twitter", "twitter", "instagram"]
    return [
        {
            "platform": platforms[idx],
            "external_id": f"demo-exam-{idx + 1}",
            "author_id": f"demo-user-{idx % 6}",
            "author_name": f"demo_source_{idx % 6}",
            "text": text,
            "created_at": (now - timedelta(minutes=idx * 3)).isoformat(),
            "raw": {"demo": True, "examReady": True},
        }
        for idx, text in enumerate(texts)
    ]
