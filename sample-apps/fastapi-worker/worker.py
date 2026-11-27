import os
from celery import Celery

celery = Celery("worker", broker=os.environ["REDIS_URL"])


@celery.task
def send_report(user_id: int):
    print(f"building report for {user_id}")
