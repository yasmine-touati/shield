FROM python:3.11-slim
WORKDIR /app

COPY demo-app/app/requirements.txt .
# PyTorch CPU (dépendance de LLM Guard) : le conteneur n'a pas de GPU, et la
# version CUDA par défaut ajoute ~3 Go de bibliothèques NVIDIA inutiles.
RUN pip install \
    --no-cache-dir \
    --disable-pip-version-check \
    --retries 10 \
    --timeout 300 \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.15.0
RUN pip install \
    --no-cache-dir \
    --disable-pip-version-check \
    --retries 10 \
    --timeout 300 \
    -r requirements.txt
RUN python -m spacy download en_core_web_sm

# Utilisateur non privilégié : il possède /app (où hr.db est créée au démarrage)
# et le cache des modèles HuggingFace.
RUN useradd --no-create-home --uid 10001 shield \
    && mkdir -p /opt/hf-cache \
    && chown shield /app /opt/hf-cache
ENV HF_HOME=/opt/hf-cache
USER shield

# Précharge les modèles HuggingFace (LLM Guard) pendant le build,
# pour qu'ils soient mis en cache dans les layers Docker plutôt que
# téléchargés à chaque démarrage du container
RUN python -c "from llm_guard.input_scanners import PromptInjection, Toxicity; PromptInjection(); Toxicity()"

COPY demo-app/app/ .
COPY framework/ /framework/

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
