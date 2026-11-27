import os
from fastapi import FastAPI
from worker import send_report

app = FastAPI()
DATABASE_URL = os.environ["DATABASE_URL"]


@app.post("/reports/{user_id}")
def queue_report(user_id: int):
    send_report.delay(user_id)
    return {"queued": True}
