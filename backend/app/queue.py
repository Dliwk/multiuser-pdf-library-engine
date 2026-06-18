from redis import Redis
from rq import Queue

from app.config import settings

redis_conn = Redis.from_url(settings.redis_url)
task_queue = Queue("pdf_processing", connection=redis_conn)
