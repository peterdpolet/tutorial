# The backend image: Django served by gunicorn.
# Build context is standard-logon/backend (see docker-compose.yml).
FROM python:3.12-slim

# No .pyc files in the image, and print output at once so `docker logs` is live.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# An ordinary user to run the app. If the app is ever compromised, the attacker
# is this user, not root. System account, fixed id, no login shell, no home.
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

# Requirements first, code second. Docker caches each step, so a code change
# does not repeat the slow package install.
COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-prod.txt

# The code is copied in as root and stays root-owned: the app user can read it
# but not rewrite it.
COPY . .

# collectstatic writes here, into a volume shared with nginx. The folder must
# exist and belong to the app user, or the volume comes up root-only and
# collectstatic fails with "Permission denied".
RUN mkdir /app/staticfiles && chown app:app /app/staticfiles

USER app

EXPOSE 8000

# 0.0.0.0 means "any network interface inside the container", so nginx in a
# different container can reach it. Logs go to stdout for `docker logs`.
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--access-logfile", "-"]
