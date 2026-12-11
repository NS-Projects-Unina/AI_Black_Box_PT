FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/gestionale.db

WORKDIR /app

# Installa le dipendenze Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia il codice dell'applicazione
COPY app.py database.py ./
COPY templates/ ./templates/
COPY static/ ./static/

# Crea un utente non-root e la directory dati per il database SQLite
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

# Inizializza il database se non presente e avvia Gunicorn
CMD ["sh", "-c", "python database.py && exec gunicorn --bind 0.0.0.0:5000 --workers 2 --threads 4 app:app"]
