# Reference environment for GaugeForge. Judges can reproduce every result with:
#   docker build -t gaugeforge .
#   docker run --rm gaugeforge            # tests + key-free demo
#   docker run --rm -p 8501:8501 gaugeforge studio
FROM python:3.12.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 OPEN_VLM_BASE_URL=http://host.docker.internal:11434/v1

WORKDIR /app
COPY requirements.lock .
RUN pip install -r requirements.lock
COPY . .
RUN pip install --no-deps -e . && chmod +x docker/entrypoint.sh

EXPOSE 8501
ENTRYPOINT ["docker/entrypoint.sh"]
CMD ["check"]
