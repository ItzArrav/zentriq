FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT=120000 \
    PLAYWRIGHT_VERSION=1.65.3 \
    NODE_VERSION=22.20.0

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates libatomic1 espeak-ng git xz-utils && rm -rf /var/lib/apt/lists/*

# Node + Lighthouse for full mobile trace audits. Chromium comes from Playwright below.
RUN curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz" -o /tmp/node.tar.xz \
    && tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 \
    && rm /tmp/node.tar.xz \
    && npm install -g lighthouse@13.8.0 \
    && npm cache clean --force

# Install Chromium before the application source so editing src/ does not
# invalidate a ~200MB browser download layer.
RUN pip install --upgrade pip \
    && pip install "playwright==${PLAYWRIGHT_VERSION}" \
    && python -m playwright install --with-deps chromium

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install . \
    && python -c "import zentriq, playwright; print('zentriq', zentriq.__version__)"

COPY .env.example ./.env.example

EXPOSE 8000
CMD ["zentriq", "serve", "--host", "0.0.0.0", "--port", "8000"]
