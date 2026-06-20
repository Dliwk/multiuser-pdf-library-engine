from redis import Redis
from rq import Queue, Worker

from app.config import settings
from app.logging_conf import setup_logging


def main():
    setup_logging()
    redis_conn = Redis.from_url(settings.redis_url)
    worker = Worker([Queue("pdf_processing", connection=redis_conn)], connection=redis_conn)
    worker.work()


if __name__ == "__main__":
    main()
