FROM python:3.11-slim
WORKDIR /app

COPY demo-app/app/requirements.txt .
RUN pip install -r requirements.txt --break-system-packages
RUN python -m spacy download en_core_web_sm

COPY demo-app/app/ .
COPY framework/ /framework/

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]