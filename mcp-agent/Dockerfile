FROM python:3.11-slim
WORKDIR /app

COPY mcp-agent/requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt

COPY mcp-agent/*.py mcp-agent/tool_pins.json ./
COPY framework/access_control/ /framework/access_control/

# Run as an unprivileged user. /audit is created here so the named audit volume
# inherits this ownership the first time it is mounted.
RUN useradd --no-create-home --uid 10001 shield \
    && mkdir -p /audit \
    && chown shield /app /audit
USER shield

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
