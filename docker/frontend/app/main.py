import os
import httpx

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Credit Scoring Frontend")

BACKEND_URL = os.getenv("BACKEND_URL", "http://credit-backend.default.svc.cluster.local:80")

# 23 сырых признака UCI Credit Card (база из 3 сем)
UCI_FIELDS = [
    ("LIMIT_BAL", "Лимит кредитной карты, NT$", "number", "200000"),
    ("AGE", "Возраст", "number", "35"),
    ("SEX", "Пол (1=муж, 2=жен)", "number", "1"),
    ("EDUCATION", "Образование (0-6)", "number", "2"),
    ("MARRIAGE", "Семейное положение (0-3)", "number", "1"),
    ("PAY_0", "Статус оплаты (свежий)", "number", "0"),
    ("PAY_2", "Статус оплаты (2 мес назад)", "number", "-1"),
    ("PAY_3", "Статус оплаты (3 мес назад)", "number", "-2"),
    ("PAY_4", "Статус оплаты (4 мес назад)", "number", "-2"),
    ("PAY_5", "Статус оплаты (5 мес назад)", "number", "-2"),
    ("PAY_6", "Статус оплаты (6 мес назад)", "number", "-2"),
    ("BILL_AMT1", "Счёт, месяц 1", "number", "50000"),
    ("BILL_AMT2", "Счёт, месяц 2", "number", "40000"),
    ("BILL_AMT3", "Счёт, месяц 3", "number", "30000"),
    ("BILL_AMT4", "Счёт, месяц 4", "number", "20000"),
    ("BILL_AMT5", "Счёт, месяц 5", "number", "10000"),
    ("BILL_AMT6", "Счёт, месяц 6", "number", "5000"),
    ("PAY_AMT1", "Внесение, месяц 1", "number", "10000"),
    ("PAY_AMT2", "Внесение, месяц 2", "number", "10000"),
    ("PAY_AMT3", "Внесение, месяц 3", "number", "10000"),
    ("PAY_AMT4", "Внесение, месяц 4", "number", "10000"),
    ("PAY_AMT5", "Внесение, месяц 5", "number", "10000"),
    ("PAY_AMT6", "Внесение, месяц 6", "number", "10000"),
]

_labels = "\n    ".join(
    f'<label>{label} <input name="{name}" type="{t}" value="{v}" required></label>'
    for name, label, t, v in UCI_FIELDS
)
_keys = ",".join(f'"{n}"' for n, _, _, _ in UCI_FIELDS)

INDEX_HTML = f"""
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Credit Scoring (UCI)</title>
  <style>
    body {{ font-family: sans-serif; max-width: 640px; margin: 40px auto; }}
    label {{ display: block; margin-top: 8px; }}
    input {{ width: 100%; padding: 6px; }}
    button {{ margin-top: 16px; padding: 10px 24px; }}
    #result {{ margin-top: 16px; font-weight: bold; }}
    h2 {{ font-size: 14px; color: #555; }}
  </style>
</head>
<body>
  <h1>Credit Scoring (UCI Credit Card)</h1>
  <form id="form">
    {_labels}
    <button type="submit">Оценить</button>
  </form>
  <div id="result"></div>
  <script>
    document.getElementById('form').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const f = new FormData(e.target);
      const payload = Object.fromEntries(f.entries());
      for (const k of [{_keys}]) {{
        payload[k] = Number(payload[k]);
      }}
      const r = await fetch('/api/predict', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify(payload),
      }});
      const data = await r.json();
      const cls = data.class === 1 ? 'Риск дефолта' : 'Низкий риск';
      document.getElementById('result').textContent =
        cls + ' (P(default)=' + data.default_probability.toFixed(4) + ', ' + data.latency_ms + ' ms)';
    }});
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return INDEX_HTML


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/predict")
async def predict(payload: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(f"{BACKEND_URL}/predict", json=payload)
        r.raise_for_status()
        return r.json()
