
from celery import Celery
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
celery_app = Celery("erp_tasks", broker=REDIS_URL, backend=REDIS_URL)
celery_app.conf.task_acks_late = True
celery_app.conf.task_routes = {
    "app.modules.sales.dte_tasks.*": {"queue": "dte"},
}

celery_app.conf.beat_schedule = {
    "poll-dte-pending-every-10min": {
        "task": "app.modules.sales.scheduler.poll_dte_pending",
        "schedule": 600.0
    }
}
