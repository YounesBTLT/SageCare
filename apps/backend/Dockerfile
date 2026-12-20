FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt /tmp/backend-requirements.txt
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r /tmp/backend-requirements.txt

RUN mkdir -p /app/apps/backend \
    && touch /app/apps/__init__.py \
    && touch /app/apps/backend/__init__.py
COPY --from=backend_app / /app/apps/backend/app
COPY --from=backend_scripts / /app/apps/backend/scripts
COPY --from=database_layer / /app/database
RUN mkdir -p /app/shared
COPY --from=shared_python_layer / /app/shared/python
COPY alembic.ini /app/alembic.ini

RUN mkdir -p /app/storage/ticket_attachments \
    && useradd --create-home --uid 10001 sagecare \
    && chown -R sagecare:sagecare /app

USER sagecare

EXPOSE 8000

CMD ["uvicorn", "apps.backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
