import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from ai_models.bot_detector import CoordinationDetector
from ai_models.meme_analyzer import MemeAnalyzer
from ai_models.text_analyzer import TextAnalyzer
from data_pipeline.ingestion import InstagramIngestor, TwitterIngestor
from data_pipeline.preprocessing import preprocess_post
from graph_engine.graph_service import GraphService

from .auth import require_role
from .config import Config
from .demo_data import seed_demo_data
from .extensions import db, jwt, socketio
from .models import Alert, AnalysisResult, AuditLog, Campaign, PasswordResetToken, SocialPost, User
from .reports import build_csv_report, build_pdf_report
from .security import audit, clear_rate_limits, create_reset_token, hash_token, rate_limit


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if app.config.get("TESTING"):
        clear_rate_limits()

    db.init_app(app)
    jwt.init_app(app)
    socketio.init_app(app, cors_allowed_origins=app.config["CORS_ORIGINS"])
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    text_analyzer = TextAnalyzer(app.config["INDICBERT_MODEL_PATH"], load_model=app.config["LOAD_AI_MODELS"])
    meme_analyzer = MemeAnalyzer(text_analyzer=text_analyzer, tesseract_languages=app.config["TESSERACT_LANGUAGES"])
    coordination_detector = CoordinationDetector(app.config["INDICSBERT_MODEL_PATH"], load_model=app.config["LOAD_AI_MODELS"])
    graph_service = GraphService(app.config)

    with app.app_context():
        db.create_all()

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "SatyaNetra"}

    @app.post("/demo/seed")
    @rate_limit
    def demo_seed():
        result = seed_demo_data(text_analyzer=text_analyzer, coordination_detector=coordination_detector)
        audit("demo.seed", result)
        db.session.commit()
        return jsonify(result)

    @app.post("/register")
    @rate_limit
    def register():
        payload = request.get_json(force=True)
        email = payload.get("email", "").lower().strip()
        password = payload.get("password", "")
        name = payload.get("name", "Analyst").strip()
        role = payload.get("role", "viewer")
        if role not in {"admin", "analyst", "viewer"}:
            return jsonify({"error": "invalid_role"}), 400
        if not email or len(password) < 8:
            return jsonify({"error": "email_and_8_char_password_required"}), 400
        if User.query.filter_by(email=email).first():
            return jsonify({"error": "email_exists"}), 409
        approved = not app.config["REQUIRE_ACCOUNT_APPROVAL"] or User.query.count() == 0
        user = User(email=email, name=name, role=role, is_approved=approved)
        user.set_password(password)
        db.session.add(user)
        audit("auth.register", {"email": email, "role": role, "approved": approved})
        db.session.commit()
        return jsonify({"id": user.id, "email": user.email, "role": user.role, "approved": user.is_approved}), 201

    @app.post("/login")
    @rate_limit
    def login():
        payload = request.get_json(force=True)
        user = User.query.filter_by(email=payload.get("email", "").lower().strip()).first()
        if not user or not user.check_password(payload.get("password", "")):
            audit("auth.login_failed", {"email": payload.get("email", "").lower().strip()})
            db.session.commit()
            return jsonify({"error": "invalid_credentials"}), 401
        if not user.is_approved:
            audit("auth.login_blocked_unapproved", {"email": user.email})
            db.session.commit()
            return jsonify({"error": "account_pending_approval"}), 403
        token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role, "email": user.email, "name": user.name},
        )
        audit("auth.login", {"email": user.email})
        db.session.commit()
        return jsonify({"access_token": token, "user": {"id": user.id, "name": user.name, "role": user.role}})

    @app.post("/password/forgot")
    @rate_limit
    def forgot_password():
        payload = request.get_json(force=True)
        email = payload.get("email", "").lower().strip()
        user = User.query.filter_by(email=email).first()
        response = {"status": "ok", "message": "If the account exists, a reset token has been generated."}
        if user:
            raw_token = create_reset_token(user.id)
            audit("auth.password_reset_requested", {"email": email})
            if app.debug or app.config.get("TESTING"):
                response["resetToken"] = raw_token
        db.session.commit()
        return jsonify(response)

    @app.post("/password/reset")
    @rate_limit
    def reset_password():
        payload = request.get_json(force=True)
        token = payload.get("token", "")
        password = payload.get("password", "")
        if len(password) < 8:
            return jsonify({"error": "8_char_password_required"}), 400
        reset = PasswordResetToken.query.filter_by(token_hash=hash_token(token), used=False).first()
        now = datetime.now(timezone.utc)
        if not reset or reset.expires_at.replace(tzinfo=timezone.utc) < now:
            return jsonify({"error": "invalid_or_expired_token"}), 400
        user = User.query.get(reset.user_id)
        user.set_password(password)
        reset.used = True
        audit("auth.password_reset_completed", {"userId": user.id})
        db.session.commit()
        return jsonify({"status": "password_updated"})

    @app.post("/admin/users/<int:user_id>/approve")
    @require_role("admin")
    @rate_limit
    def approve_user(user_id):
        user = User.query.get_or_404(user_id)
        user.is_approved = True
        audit("admin.user_approved", {"userId": user.id})
        db.session.commit()
        return jsonify({"id": user.id, "approved": user.is_approved})

    @app.post("/fetch/twitter")
    @require_role("analyst")
    @rate_limit
    def fetch_twitter():
        payload = request.get_json(silent=True) or {}
        ingestor = TwitterIngestor(app.config["TWITTER_BEARER_TOKEN"])
        posts = ingestor.fetch(query=payload.get("query", "misinformation lang:hi"), limit=int(payload.get("limit", 25)))
        stored = _store_posts(posts)
        audit("data.fetch_twitter", {"stored": stored})
        db.session.commit()
        return jsonify({"stored": stored, "source": "twitter"})

    @app.post("/fetch/instagram")
    @require_role("analyst")
    @rate_limit
    def fetch_instagram():
        payload = request.get_json(silent=True) or {}
        ingestor = InstagramIngestor(
            access_token=app.config["INSTAGRAM_ACCESS_TOKEN"],
            account_id=app.config["INSTAGRAM_BUSINESS_ACCOUNT_ID"],
        )
        posts = ingestor.fetch(hashtag=payload.get("hashtag", "factcheck"), limit=int(payload.get("limit", 25)))
        stored = _store_posts(posts)
        audit("data.fetch_instagram", {"stored": stored})
        db.session.commit()
        return jsonify({"stored": stored, "source": "instagram"})

    @app.post("/analyze/post")
    @jwt_required(optional=True)
    @rate_limit
    def analyze_post():
        payload = request.get_json(force=True)
        normalized = preprocess_post(payload)
        result = text_analyzer.analyze(normalized["text"], normalized["language"])
        bot_probability = coordination_detector.estimate_bot_probability([normalized])
        risk_score = round((result["propaganda_score"] * 0.65) + (bot_probability * 0.35), 4)
        analysis = AnalysisResult(
            post_id=payload.get("post_id"),
            text=normalized["text"],
            propaganda_score=result["propaganda_score"],
            bot_probability=bot_probability,
            risk_score=risk_score,
            language=normalized["language"],
            labels=result["labels"],
            explanation=result["explanation"],
        )
        db.session.add(analysis)
        if risk_score >= 0.7:
            alert = Alert(title="High-risk post detected", severity="high", message=normalized["text"][:280])
            db.session.add(alert)
            db.session.flush()
            socketio.emit("alert:new", _alert_payload(alert))
        audit("analysis.post", {"riskScore": risk_score})
        db.session.commit()
        return jsonify(_analysis_payload(analysis))

    @app.post("/analyze/meme")
    @jwt_required(optional=True)
    @rate_limit
    def analyze_meme():
        payload = request.get_json(force=True)
        result = meme_analyzer.analyze(image_path=payload.get("image_path"), image_url=payload.get("image_url"), caption=payload.get("caption", ""))
        audit("analysis.meme", {"riskScore": result["riskScore"]})
        db.session.commit()
        return jsonify(result)

    @app.post("/analyze/network")
    @require_role("analyst")
    @rate_limit
    def analyze_network():
        posts = [preprocess_post(p.raw | {"text": p.text, "created_at": p.created_at.isoformat(), "hashtags": p.hashtags, "author_id": p.author_id}) for p in SocialPost.query.limit(5000).all()]
        campaigns = coordination_detector.detect_campaigns(posts)
        for campaign in campaigns:
            db.session.add(Campaign(**campaign))
        audit("analysis.network", {"campaigns": len(campaigns)})
        db.session.commit()
        return jsonify({"campaigns": campaigns})

    @app.post("/graph/build")
    @require_role("analyst")
    @rate_limit
    def graph_build():
        posts = SocialPost.query.order_by(SocialPost.created_at.desc()).limit(2000).all()
        graph = graph_service.build_from_posts(posts)
        metrics = graph_service.compute_metrics(graph)
        metrics["neo4jSynced"] = graph_service.sync_to_neo4j(posts)
        audit("graph.build", metrics)
        db.session.commit()
        return jsonify(metrics)

    @app.get("/graph/communities")
    @jwt_required(optional=True)
    def graph_communities():
        posts = SocialPost.query.order_by(SocialPost.created_at.desc()).limit(2000).all()
        graph = graph_service.build_from_posts(posts)
        return jsonify(graph_service.communities(graph))

    @app.get("/dashboard/overview")
    @jwt_required(optional=True)
    def dashboard_overview():
        total_posts = SocialPost.query.count()
        total_alerts = Alert.query.count()
        high_risk = AnalysisResult.query.filter(AnalysisResult.risk_score >= 0.7).count()
        campaigns = Campaign.query.order_by(Campaign.risk_score.desc()).limit(8).all()
        recent_alerts = Alert.query.order_by(Alert.created_at.desc()).limit(10).all()
        trends = _risk_trends()
        return jsonify(
            {
                "totalPosts": total_posts,
                "activeAlerts": total_alerts,
                "highRiskPosts": high_risk,
                "botProbability": _bot_probability(),
                "trends": trends,
                "campaigns": [_campaign_payload(c) for c in campaigns],
                "alerts": [_alert_payload(a) for a in recent_alerts],
            }
        )

    @app.get("/alerts")
    @jwt_required(optional=True)
    def alerts():
        rows = Alert.query.order_by(Alert.created_at.desc()).limit(100).all()
        return jsonify({"alerts": [_alert_payload(a) for a in rows]})

    @app.get("/reports")
    @require_role("viewer")
    @rate_limit
    def reports():
        fmt = request.args.get("format", "csv").lower()
        campaigns = Campaign.query.order_by(Campaign.created_at.desc()).limit(200).all()
        alerts = Alert.query.order_by(Alert.created_at.desc()).limit(200).all()
        audit("reports.export", {"format": fmt})
        db.session.commit()
        if fmt == "pdf":
            path = build_pdf_report(campaigns, alerts)
            return send_file(path, as_attachment=True, download_name="satyanetra_report.pdf")
        path = build_csv_report(campaigns, alerts)
        return send_file(path, as_attachment=True, download_name="satyanetra_report.csv")

    @app.get("/admin/audit-logs")
    @require_role("admin")
    def audit_logs():
        rows = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
        return jsonify(
            {
                "logs": [
                    {
                        "id": row.id,
                        "actorId": row.actor_id,
                        "action": row.action,
                        "ipAddress": row.ip_address,
                        "metadata": row.metadata_json,
                        "createdAt": row.created_at.isoformat(),
                    }
                    for row in rows
                ]
            }
        )

    def _store_posts(posts):
        stored = 0
        for item in posts:
            existing = SocialPost.query.filter_by(platform=item["platform"], external_id=item["external_id"]).first()
            if existing:
                continue
            normalized = preprocess_post(item)
            db.session.add(
                SocialPost(
                    platform=item["platform"],
                    external_id=item["external_id"],
                    author_id=item["author_id"],
                    author_name=item.get("author_name", ""),
                    text=normalized["text"],
                    language=normalized["language"],
                    hashtags=normalized["hashtags"],
                    media_url=item.get("media_url", ""),
                    raw=item,
                    created_at=normalized["created_at"],
                )
            )
            stored += 1
        db.session.commit()
        return stored

    def _risk_trends():
        rows = AnalysisResult.query.order_by(AnalysisResult.created_at.desc()).limit(30).all()
        if not rows:
            return [
                {"time": "09:00", "risk": 31, "volume": 120},
                {"time": "10:00", "risk": 44, "volume": 260},
                {"time": "11:00", "risk": 72, "volume": 610},
                {"time": "12:00", "risk": 58, "volume": 430},
            ]
        return [
            {"time": row.created_at.strftime("%H:%M"), "risk": round(row.risk_score * 100), "volume": 1}
            for row in reversed(rows)
        ]

    def _bot_probability():
        rows = AnalysisResult.query.order_by(AnalysisResult.created_at.desc()).limit(100).all()
        if not rows:
            return 0.0
        return round(sum(row.bot_probability for row in rows) / len(rows), 4)

    return app


def _analysis_payload(row):
    return {
        "id": row.id,
        "propagandaScore": row.propaganda_score,
        "botProbability": row.bot_probability,
        "riskScore": row.risk_score,
        "language": row.language,
        "labels": row.labels,
        "explanation": row.explanation,
    }


def _campaign_payload(row):
    return {
        "id": row.id,
        "name": row.name,
        "riskScore": row.risk_score,
        "velocity": row.velocity,
        "sharedHashtags": row.shared_hashtags,
        "summary": row.summary,
    }


def _alert_payload(row):
    return {
        "id": row.id,
        "title": row.title,
        "severity": row.severity,
        "message": row.message,
        "status": row.status,
        "createdAt": row.created_at.isoformat(),
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    socketio.run(create_app(), host="0.0.0.0", port=port, debug=debug)
