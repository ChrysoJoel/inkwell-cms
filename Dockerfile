FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt && adduser --disabled-password --gecos '' appuser
COPY --chown=appuser:appuser . .
RUN mkdir -p /app/staticfiles && chown appuser:appuser /app/staticfiles
USER appuser
RUN DEBUG=true python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["sh", "scripts/start.sh"]
