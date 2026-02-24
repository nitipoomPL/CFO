"""
AI CFO - Background Worker

RQ worker for background job processing.
Currently handles:
- CSV/Excel import jobs

Run with: python -m app.workers.run_worker
"""
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from redis import Redis
from rq import Worker, Queue

from app.config import get_settings

settings = get_settings()


def run_worker():
    """Run the RQ worker."""
    redis_conn = Redis.from_url(settings.redis_url)
    
    # Create queues with redis connection
    queues = [
        Queue("imports", connection=redis_conn),
        Queue("alerts", connection=redis_conn),
        Queue("default", connection=redis_conn),
    ]
    
    worker = Worker(queues, connection=redis_conn, name="aicfo-worker")
    worker.work(with_scheduler=True)


if __name__ == "__main__":
    run_worker()
