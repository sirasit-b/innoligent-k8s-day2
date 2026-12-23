import os, time, datetime as dt
import httpx, pymysql
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DB = dict(host=os.getenv("DB_HOST", "db"), port=int(os.getenv("DB_PORT", "3306")),
          user=os.getenv("DB_USER", "sales"), password=os.getenv("DB_PASSWORD", ""),
          database=os.getenv("DB_NAME", "salesdb"), cursorclass=pymysql.cursors.DictCursor, autocommit=True)
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://payment:8080")
PAYMENT_API_KEY = os.getenv("PAYMENT_API_KEY", "")
PAYMENT_TIMEOUT = float(os.getenv("PAYMENT_TIMEOUT", "3"))

app = FastAPI(title="Sales API", version=APP_VERSION)

def conn():
    return pymysql.connect(**DB)

class Sale(BaseModel):
    product: str
    qty: int
    price: float

@app.get("/")
def root():
    return {"app": "sales-api", "version": APP_VERSION, "host": os.uname().nodename}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def ready():
    try:
        with conn() as c, c.cursor() as cur:
            cur.execute("SELECT 1")
        return {"status": "ready"}
    except Exception as e:
        raise HTTPException(503, f"db not ready: {e.__class__.__name__}")

@app.post("/sales", status_code=201)
def create_sale(s: Sale):
    with conn() as c, c.cursor() as cur:
        cur.execute("INSERT INTO sales(product, qty, price) VALUES (%s,%s,%s)", (s.product, s.qty, s.price))
        return {"id": cur.lastrowid, **s.model_dump()}

@app.get("/sales")
def list_sales():
    with conn() as c, c.cursor() as cur:
        cur.execute("SELECT id, product, qty, price, paid, created_at FROM sales ORDER BY id")
        return cur.fetchall()

@app.get("/reports/daily")
def daily_report():
    with conn() as c, c.cursor() as cur:
        cur.execute("""SELECT DATE(created_at) AS day, COUNT(*) AS orders,
                       SUM(qty*price) AS total FROM sales GROUP BY DATE(created_at) ORDER BY day""")
        return cur.fetchall()

@app.post("/sales/{sale_id}/pay")
def pay(sale_id: int):
    with conn() as c, c.cursor() as cur:
        cur.execute("SELECT id, qty, price FROM sales WHERE id=%s", (sale_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "sale not found")
        amount = float(row["qty"] * row["price"])
        try:
            r = httpx.post(f"{PAYMENT_URL}/charge", json={"sale_id": sale_id, "amount": amount},
                           headers={"X-API-Key": PAYMENT_API_KEY}, timeout=PAYMENT_TIMEOUT)
        except httpx.TimeoutException:
            raise HTTPException(504, f"payment timeout after {PAYMENT_TIMEOUT}s")
        except httpx.ConnectError as e:
            raise HTTPException(502, f"cannot reach payment: {e}")
        if r.status_code != 200:
            raise HTTPException(502, f"payment error {r.status_code}: {r.text}")
        cur.execute("UPDATE sales SET paid=1 WHERE id=%s", (sale_id,))
        return {"sale_id": sale_id, "amount": amount, "payment": r.json()}
