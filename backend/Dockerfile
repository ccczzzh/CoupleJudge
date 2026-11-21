FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt requirements-mysql.txt ./

RUN python -m pip install --no-cache-dir -r requirements-mysql.txt

RUN useradd --create-home --uid 10001 appuser

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser p1c_gate.py ./p1c_gate.py

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "python -B -c \"from p1c_gate import require_entrypoint; require_entrypoint('container_startup')\" && exec python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
