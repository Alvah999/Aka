FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m aka && mkdir -p /data && chown aka:aka /data
USER aka
ENV AKA_DB=/data/aka.db
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
