import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///satyanetra.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", secrets.token_urlsafe(48))
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
    TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")
    INSTAGRAM_ACCESS_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    INSTAGRAM_BUSINESS_ACCOUNT_ID = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    INDICBERT_MODEL_PATH = os.getenv("INDICBERT_MODEL_PATH", "ai4bharat/indic-bert")
    INDICSBERT_MODEL_PATH = os.getenv("INDICSBERT_MODEL_PATH", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    LOAD_AI_MODELS = os.getenv("LOAD_AI_MODELS", "false").lower() == "true"
    TESSERACT_LANGUAGES = os.getenv("TESSERACT_LANGUAGES", "eng+hin+ben+tam+mar")
    RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))
    REQUIRE_ACCOUNT_APPROVAL = os.getenv("REQUIRE_ACCOUNT_APPROVAL", "false").lower() == "true"
