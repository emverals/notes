FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p data

ENV FLASK_APP=app.py
ENV FLASK_DEBUG=0

EXPOSE 5000

VOLUME ["/app/data"]
VOLUME ["/app/backups"]

HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

RUN useradd -r -s /bin/false appuser && chown -R appuser:appuser /app
USER appuser

CMD ["python", "-m", "flask", "run", "--host=0.0.0.0"]
