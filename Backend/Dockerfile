FROM python:3.14-slim

WORKDIR /app

COPY Backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY Backend/main.py Backend/main.py
COPY Models/ Models/
COPY Data/vector_store/ Data/vector_store/

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "main:app", "--app-dir", "Backend", "--host", "0.0.0.0", "--port", "8000"]