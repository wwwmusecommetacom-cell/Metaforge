# MetaForge daemon -- stdlib only, no pip installs, ARM64 + x86_64.
FROM python:3.12-slim
RUN useradd -m metaforge && mkdir -p /data/state && chown -R metaforge /data
WORKDIR /app
COPY . /app
USER metaforge
ENV PORT=7860 METAFORGE_STATE_DIR=/data/state PYTHONUNBUFFERED=1
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:7860/health')" || exit 1
CMD ["python3", "daemon.py"]
