# Builds the live site. Two stages: the first installs everything, and the second
# keeps only what's needed to run.

FROM python:3.12-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /bin/uv
WORKDIR /app
# Use the image's Python, and prepare code in advance so the site wakes up faster.
ENV UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Packages first. Docker reuses this step until the lock file changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY . .
# Production settings need these values to load. They're invented, used only for
# this one command, and not kept in the image.
RUN DJANGO_SETTINGS_MODULE=config.settings.production \
    SECRET_KEY=build-only ALLOWED_HOSTS=build.invalid CSRF_TRUSTED_ORIGINS=https://build.invalid \
    DATABASE_URL=postgres://build@build.invalid/build \
    OIDC_ISSUER=https://build.invalid/ OIDC_CLIENT_ID=build OIDC_CLIENT_SECRET=build \
    .venv/bin/python manage.py collectstatic --noinput \
    && .venv/bin/python -m compileall -q accounts config library


FROM python:3.12-slim-trixie
WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

# The site runs as this user, which can read the code but not change it.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY --from=build /app /app
USER 10001

EXPOSE 8000
# One process with 8 threads suits a small machine, because most of the time is
# spent waiting for the database. There's no access log on purpose: it would
# record every address people open, including invite links.
CMD ["gunicorn", "config.wsgi", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", "--worker-tmp-dir", "/dev/shm"]
