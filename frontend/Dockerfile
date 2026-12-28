FROM node:22.21.1-alpine AS builder
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
COPY assets/ /app/assets/
COPY VERSION /app/VERSION
COPY CHANGELOG.md /app/CHANGELOG.md
COPY docs/ /app/docs/
RUN npm run build && chmod -R a+rX dist
FROM nginx:1.28.0-alpine
RUN apk upgrade --no-cache
ENV NGINX_ENVSUBST_FILTER=^TRUSTED_PROXY$$
COPY deploy/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder /app/frontend/dist /usr/share/nginx/html
