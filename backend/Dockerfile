FROM python:3.12-slim
WORKDIR /app
# DejaVu draws Mongolian Cyrillic, Noto CJK draws Chinese lyrics.
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core fonts-noto-cjk && rm -rf /var/lib/apt/lists/*
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m aka && mkdir -p /data && chown aka:aka /data
USER aka
ENV AKA_DB=/data/aka.db AKA_MEDIA_DIR=/data/media
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
