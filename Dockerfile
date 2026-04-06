# Use Python 3.11 slim image for a smaller footprint
FROM python:3.11-slim

# Prevent Python from writing pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory
WORKDIR /app

# Install dependencies first (to cache this layer)
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Ensure gunicorn is installed, even if it's missing from requirements.txt
RUN pip install gunicorn

# Copy the rest of the application
COPY . /app/

# Expose the port Gunicorn will run on
EXPOSE 8000
