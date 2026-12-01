FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
# Normalise Windows line endings so the entrypoint runs on Linux.
RUN sed -i 's/\r$//' start.sh && chmod +x start.sh \
    && useradd --create-home --uid 1000 detective \
    && mkdir -p /app/media /app/staticfiles \
    && chown -R detective:detective /app
USER detective

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/api/enigmes/', timeout=4)" || exit 1

CMD ["./start.sh"]
