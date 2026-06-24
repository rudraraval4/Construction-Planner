# syntax=docker/dockerfile:1

# --- Builder: produce static assets ---
FROM node:20-alpine AS builder

WORKDIR /app

# VITE_* values are inlined at build time, so they must be provided as build args.
ARG VITE_API_URL=http://localhost:8000
ARG VITE_SENTRY_DSN=
ENV VITE_API_URL=$VITE_API_URL \
    VITE_SENTRY_DSN=$VITE_SENTRY_DSN

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# --- Runtime: serve with nginx ---
FROM nginx:1.27-alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK CMD wget -qO- http://localhost/ >/dev/null 2>&1 || exit 1
