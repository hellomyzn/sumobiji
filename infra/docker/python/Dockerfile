# ------------------------
# 1. builder stage
# ------------------------
FROM python:3.11-slim-bullseye AS builder

WORKDIR /app

RUN pip install --upgrade pip && \
    pip install poetry --no-cache-dir && \
    poetry config virtualenvs.create false

COPY src/pyproject.toml src/poetry.lock* ./
RUN poetry install --no-root

# ------------------------
# 2. dev stage
# ------------------------
FROM python:3.11-slim-bullseye AS dev

ARG USER_NAME
ARG GROUP_NAME
ARG UID
ARG GID
ARG WORKDIR
ARG TZ

ENV TZ=${TZ}

RUN apt-get update && \
    apt-get install -y --no-install-recommends git vim && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd -g ${GID} ${GROUP_NAME} && \
    useradd -lm -s /bin/bash -u ${UID} -g ${GID} ${USER_NAME}

RUN mkdir -p ${WORKDIR}
WORKDIR ${WORKDIR}

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/pytest /usr/local/bin/ruff /usr/local/bin/mypy /usr/local/bin/

USER ${USER_NAME}

CMD ["bash"]
