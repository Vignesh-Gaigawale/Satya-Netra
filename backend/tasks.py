from celery import Celery

from .config import Config

celery_app = Celery("satyanetra", broker=Config.REDIS_URL, backend=Config.REDIS_URL)


@celery_app.task(name="satyanetra.process_post")
def process_post(payload):
    from ai_models.text_analyzer import TextAnalyzer
    from data_pipeline.preprocessing import preprocess_post

    normalized = preprocess_post(payload)
    return TextAnalyzer().analyze(normalized["text"], normalized["language"])
