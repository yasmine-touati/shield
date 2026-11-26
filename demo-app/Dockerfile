FROM python:3.11-slim
WORKDIR /app

COPY demo-app/app/requirements.txt .
RUN pip install \
    --no-cache-dir \
    --disable-pip-version-check \
    --retries 10 \
    --timeout 300 \
    -r requirements.txt
RUN python -m spacy download en_core_web_sm

# Précharge les modèles HuggingFace (LLM Guard) pendant le build,
# pour qu'ils soient mis en cache dans les layers Docker plutôt que
# téléchargés à chaque démarrage du container
RUN python -c "from llm_guard.input_scanners import PromptInjection, Toxicity; PromptInjection(); Toxicity()"

COPY demo-app/app/ .
COPY framework/ /framework/

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]