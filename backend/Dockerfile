# SwasthyaSetu backend image for local/demo Docker runs.
FROM python:3.12-slim

# Keep Python output visible and avoid writing .pyc files in the container.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer.
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements.txt

# Copy the Django project into the image.
COPY . .

EXPOSE 8000

# Default command; docker-compose runs migrations before starting the server.
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
