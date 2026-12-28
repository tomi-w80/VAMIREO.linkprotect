FROM python:3.12.12-slim AS wheels
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev libkrb5-dev && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir=/wheels -r requirements.txt

FROM python:3.12.12-slim
WORKDIR /app/backend
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends libgssapi-krb5-2 libkrb5-3 && rm -rf /var/lib/apt/lists/* && useradd --system --uid 10001 --create-home app
COPY backend/requirements.txt .
RUN --mount=type=bind,from=wheels,source=/wheels,target=/wheels pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt
COPY VERSION CHANGELOG.md /app/
COPY backend/app app
COPY backend/alembic.ini .
COPY backend/migrations migrations
COPY deploy/krb5.conf /etc/krb5.conf
# Unabhaengig von den Dateirechten im Arbeitsverzeichnis des Servers lesbar
RUN chmod -R a+rX /app /etc/krb5.conf
USER 10001
CMD ["uvicorn", "app.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000", "--h11-max-incomplete-event-size", "65536", "--no-access-log", "--no-proxy-headers"]
