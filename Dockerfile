FROM python:3.12-slim
WORKDIR /app
COPY app.py index.html ./
ENV DB_PATH=/data/vocab.db PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python","app.py"]
