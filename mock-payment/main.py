import os, time, uuid
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

API_KEY = os.getenv("API_KEY", "demo-key-123")
DELAY = float(os.getenv("DELAY_SECONDS", "0"))
app = FastAPI(title="Mock Payment Gateway")

class Charge(BaseModel):
    sale_id: int
    amount: float

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/charge")
def charge(c: Charge, x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(401, "invalid api key")
    time.sleep(DELAY)
    return {"status": "approved", "transaction_id": "TX-" + uuid.uuid4().hex[:8].upper(), "amount": c.amount}
