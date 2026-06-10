FROM python:3.12-slim

# Boas práticas de segurança: usuário não-root
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd -m appuser && mkdir -p /data && chown -R appuser:appuser /data /app
USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# --preload: cria a app (e roda db.create_all()) uma única vez no
# processo master antes do fork dos workers, evitando condição de
# corrida no SQLite ao criar as tabelas.
CMD ["gunicorn", "--config", "gunicorn.conf.py", "--preload", "--bind", "0.0.0.0:8080", "--workers", "2", "run:app"]
