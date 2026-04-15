FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from current directory (project/)
COPY requirements.txt .

# Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the project files
COPY . .

# Expose port
EXPOSE 5000

# Set PYTHONPATH
ENV PYTHONPATH=/app

# Run with Gunicorn
# Module is now just 'app' since we are inside the project folder
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]