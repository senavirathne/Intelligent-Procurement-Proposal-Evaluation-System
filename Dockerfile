# Hugging Face Spaces (Docker SDK) image for the IPPES dashboard.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/home/user/.cache/huggingface IPPES_LIVE_LLM=0
RUN useradd --create-home --uid 1000 user
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements.txt

COPY --chown=user . .
RUN mkdir -p static/documents && cp coursework/documents/*.pdf static/documents/ && chown -R user static
USER user

# Fetch the embedding model during the build, so uploaded proposals are indexed without a wait.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5')"

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
