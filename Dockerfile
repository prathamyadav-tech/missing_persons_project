FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UPLOAD_ROOT=/home/user/app/uploads \
    DEEPFACE_HOME=/home/user/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"

WORKDIR /home/user/app

COPY --chown=user:user requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY --chown=user:user . .

RUN mkdir -p uploads/missing uploads/unidentified

RUN python -c "from deepface import DeepFace; DeepFace.build_model('VGG-Face')"

EXPOSE 7860

CMD ["sh", "-c", "python ensure_schema.py && streamlit run Home.py --server.port=7860 --server.address=0.0.0.0 --server.headless=true"]
