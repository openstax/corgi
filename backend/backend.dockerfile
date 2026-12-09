FROM public.ecr.aws/lts/ubuntu:24.04_stable@sha256:e700eff42bffb30b0aa37029e5a9083745fbb1fa86420711b2c9639b51fc77f7 AS base

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update -qq \
 && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libpq5 \
    libxml2 \
    libxslt1.1 \
 && rm -rf /var/lib/apt/lists/*

FROM base AS uv-base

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

FROM uv-base AS dev-builder

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never

COPY ./app/pyproject.toml ./app/uv.lock ./app/.python-version ./app/.uv-version /build/
WORKDIR /build

RUN python_path="$(cat /tmp/python-path)" && \
  test "$("$python_path" -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')" = "$(cat .python-version)" && \
  uv sync --locked --python "$python_path"

FROM uv-base AS prod-builder

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never

COPY ./app/pyproject.toml ./app/uv.lock ./app/.python-version ./app/.uv-version /build/
WORKDIR /build

RUN python_path="$(cat /tmp/python-path)" && \
  test "$("$python_path" -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')" = "$(cat .python-version)" && \
  uv sync --locked --no-dev --python "$python_path"

FROM base AS dev-runner

# install wait-for-it
# allows us to wait for specific services to be up before executing scripts
RUN curl https://raw.githubusercontent.com/vishnubob/wait-for-it/54d1f0bfeb6557adf8a3204455389d0901652242/wait-for-it.sh \
  -o /usr/local/bin/wait-for-it && chmod a+x /usr/local/bin/wait-for-it

# Copy the exact managed Python used to create the virtual environment.
COPY --from=uv-base /opt/python /opt/python
COPY --from=dev-builder /opt/venv /opt/venv

# Use the copied environment and its interpreter.
ENV PATH="/opt/venv/bin:/opt/python/bin:$PATH"

# add our app to the path
ENV PYTHONPATH="/app"

COPY ./docker/start.sh /start.sh
RUN chmod +x /start.sh

COPY ./docker/gunicorn.conf.py /gunicorn.conf.py

COPY ./app /app
WORKDIR /app

EXPOSE 3000
EXPOSE 8888
EXPOSE 80

CMD ["/start.sh"]

FROM base AS prod-runner

# install wait-for-it
# allows us to wait for specific services to be up before executing scripts
RUN curl https://raw.githubusercontent.com/vishnubob/wait-for-it/54d1f0bfeb6557adf8a3204455389d0901652242/wait-for-it.sh \
  -o /usr/local/bin/wait-for-it && chmod a+x /usr/local/bin/wait-for-it

# Copy the exact managed Python used to create the virtual environment.
COPY --from=uv-base /opt/python /opt/python
COPY --from=prod-builder /opt/venv /opt/venv

# Use the copied environment and its interpreter.
ENV PATH="/opt/venv/bin:/opt/python/bin:$PATH"

# add our app to the path
ENV PYTHONPATH="/app"

COPY ./docker/start.sh /start.sh
RUN chmod +x /start.sh

COPY ./docker/gunicorn.conf.py /gunicorn.conf.py

COPY ./app /app
WORKDIR /app

EXPOSE 8888
EXPOSE 80

CMD ["/start.sh"]
