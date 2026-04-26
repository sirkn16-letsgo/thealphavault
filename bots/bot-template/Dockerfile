FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Strategy image will COPY its own strategy.py over this template's defaults
COPY bot.py polymarket_adapter.py ./

EXPOSE 8080

# Strategies override CMD with their entrypoint module
CMD ["python", "-c", "print('bot-template is a base image; subclass it in a strategy')"]
