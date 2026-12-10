# Image CPU. Dipakai untuk sesi pengukuran tanpa GPU dan untuk uji cepat.
#
# Build  : docker build -t usada-server-cpu --build-arg TORCH_VERSION=<versi di venv> .
# Run    : docker run -d --name usada -p 7860:7860 \
#              -e ACTIVE_MODELS=mobilenet -e USE_YOLO=0 -e USE_GRADCAM=0 usada-server-cpu
FROM python:3.12-slim

ARG TORCH_VERSION=""
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=7860

WORKDIR /app

RUN pip install "torch${TORCH_VERSION:+==${TORCH_VERSION}}" torchvision \
        --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN grep -v -i -E "^(opencv|torch)" requirements.txt > req_docker.txt \
    && pip install -r req_docker.txt \
    && pip uninstall -y opencv-python opencv-python-headless \
    && pip install opencv-python-headless

COPY . .

EXPOSE 7860

ENV GUNICORN_WORKERS=1 GUNICORN_THREADS=4 GUNICORN_TIMEOUT=120
CMD ["sh", "-c", "exec gunicorn -b 0.0.0.0:${PORT} -w ${GUNICORN_WORKERS} --threads ${GUNICORN_THREADS} -t ${GUNICORN_TIMEOUT} app:app"]
