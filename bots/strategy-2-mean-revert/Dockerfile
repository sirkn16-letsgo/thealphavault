FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY bot-template/requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY bot-template/bot.py bot-template/polymarket_adapter.py ./
COPY strategy-2-mean-revert/strategy.py ./

EXPOSE 8080

CMD ["uvicorn", "strategy:app", "--host", "0.0.0.0", "--port", "8080"]
