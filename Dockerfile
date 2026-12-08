# Serving image for the signals API.
#
# Installs requirements-serve.txt, not requirements.txt: TensorFlow, PyTorch
# and Transformers are training-time dependencies and the API never imports
# them. That keeps the image small enough to build on a free tier and to
# start quickly.
#
# Hugging Face Spaces expects the container to listen on 7860; PORT overrides
# it, so the same image runs anywhere.

FROM python:3.12-slim

WORKDIR /app

# xgboost needs libgomp at runtime; build tools are not required for wheels.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-serve.txt .
RUN pip install --no-cache-dir --timeout 300 -r requirements-serve.txt

COPY . .

# Spaces runs the container as a non-root user; make sure it can read the app.
RUN chmod -R a+rX /app

ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn signals.signal_api:app --host 0.0.0.0 --port ${PORT:-7860}"]
