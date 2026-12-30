# The web image: nginx serving the built Vue app, in front of the backend.
# Build context is the standard-logon folder (see docker-compose.yml).

# --- Stage 1: build the Vue app. Node lives only in this stage. ---
FROM node:24-alpine AS build
WORKDIR /build
# Package lists first, code second, so a code change does not repeat npm ci.
COPY frontend/package.json frontend/package-lock.json ./
# npm ci installs exactly what the lock file says, the same on every machine.
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: the image that actually runs. No Node, only nginx and the build. ---
FROM nginx:1.28-alpine
COPY web/nginx.conf /etc/nginx/conf.d/default.conf
COPY web/proxy.conf /etc/nginx/standard-logon-proxy.conf
COPY --from=build /build/dist /usr/share/nginx/html
