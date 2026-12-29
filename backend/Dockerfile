FROM python:3.12-slim

WORKDIR /code

# Primero las dependencias (así Docker las cachea si no cambian)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Render indica el puerto en la variable PORT; en local se usa el 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
