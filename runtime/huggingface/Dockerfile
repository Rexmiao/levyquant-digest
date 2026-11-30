FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid 1000 --create-home --shell /usr/sbin/nologin app

WORKDIR /home/app/app

COPY requirements-cloud.txt ./requirements-cloud.txt
RUN pip install --no-cache-dir --only-binary=:all: -r requirements-cloud.txt

COPY --chown=1000:1000 levyquant/__init__.py levyquant/daily.py levyquant/editor.py levyquant/feeds.py levyquant/moomoo.py levyquant/render.py levyquant/smtp_delivery.py levyquant/sources.py levyquant/source_settings.py levyquant/state_store.py levyquant/space_app.py levyquant/subscriptions.py levyquant/subscription_mail.py levyquant/ses_api.py levyquant/admin_auth.py levyquant/delivery_reports.py levyquant/archive.py levyquant/prediction_markets.py levyquant/coverage_research.py levyquant/key_dates.py levyquant/editor_picks.py ./levyquant/
COPY --chown=1000:1000 config/cloud.json config/official-sources.json config/friend-sources.json config/coverage-research.json config/key-dates.json ./config/
COPY --chown=1000:1000 tools/editor-output.schema.json ./tools/editor-output.schema.json
COPY --chown=1000:1000 agent.prompt.md ./agent.prompt.md
COPY --chown=1000:1000 runtime/huggingface/static/index.html runtime/huggingface/static/admin.html runtime/huggingface/static/archive.html runtime/huggingface/static/calendar.html runtime/huggingface/static/app.js runtime/huggingface/static/app.css runtime/huggingface/static/favicon.svg ./runtime/huggingface/static/

USER 1000:1000
EXPOSE 7860

CMD ["python", "-m", "levyquant.space_app"]
