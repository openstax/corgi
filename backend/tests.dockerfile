FROM public.ecr.aws/lts/ubuntu:24.04_stable@sha256:e700eff42bffb30b0aa37029e5a9083745fbb1fa86420711b2c9639b51fc77f7

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update -qq \
 && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    fonts-freefont-ttf \
    fonts-ipafont-gothic \
    fonts-liberation \
    fonts-noto-color-emoji \
    fonts-tlwg-loma-otf \
    fonts-unifont \
    fonts-wqy-zenhei \
    libatomic1 \
    libasound2t64 \
    libatk-bridge2.0-0t64 \
    libatk1.0-0t64 \
    libatspi2.0-0t64 \
    libcairo-gobject2 \
    libcairo2 \
    libcups2t64 \
    libdbus-1-3 \
    libdrm2 \
    libfontconfig1 \
    libfreetype6 \
    libgbm1 \
    libglib2.0-0t64 \
    libgtk-3-0t64 \
    libpq-dev \
    libpq5 \
    libnspr4 \
    libnss3 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libwayland-client0 \
    libxml2 \
    libxslt1.1 \
    libx11-6 \
    libx11-xcb1 \
    libxcb1 \
    libxcb-shm0 \
    libxcomposite1 \
    libxcursor1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxi6 \
    libxkbcommon0 \
    libxrandr2 \
    libxrender1 \
    xvfb \
    xfonts-cyrillic \
    xfonts-scalable \
 && rm -rf /var/lib/apt/lists/*

# copy files
COPY ./app/.uv-version ./app/.python-version /tmp/
RUN set -eu; \
  uv_version="$(cat /tmp/.uv-version)"; \
  curl -LsSf "https://astral.sh/uv/${uv_version}/install.sh" -o /tmp/uv-install.sh; \
  env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh /tmp/uv-install.sh; \
  test "$(uv --version | awk '{print $2}')" = "$uv_version"

ENV UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_PYTHON_BIN_DIR=/opt/python/bin \
    UV_PYTHON_CPYTHON_BUILD=20260718

RUN set -eu; \
  python_version="$(cat /tmp/.python-version)"; \
  uv python install "$python_version" --install-dir /opt/python; \
  uv python find --managed-python --resolve-links "$python_version" > /tmp/python-path

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PATH="/opt/venv/bin:/opt/python/bin:$PATH"

COPY ./app/pyproject.toml ./app/uv.lock ./app/.python-version ./app/.uv-version /build/

# change working directory
WORKDIR /build

# Playwright 1.43's --with-deps list uses Ubuntu 22 package names; install its
# Chromium dependencies above using Ubuntu 24 package names, then fetch Chromium.
RUN python_path="$(cat /tmp/python-path)" && \
  test "$("$python_path" -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')" = "$(cat .python-version)" && \
  uv sync --locked --python "$python_path" && \
  playwright install chromium

RUN curl https://raw.githubusercontent.com/vishnubob/wait-for-it/54d1f0bfeb6557adf8a3204455389d0901652242/wait-for-it.sh \
  -o /usr/local/bin/wait-for-it && chmod a+x /usr/local/bin/wait-for-it

WORKDIR /app/

COPY ./app /app

# make sure we use the virtualenv
ENV PATH="/opt/venv/bin:/opt/python/bin:$PATH"

# add our app to the path
ENV PYTHONPATH="/app"
