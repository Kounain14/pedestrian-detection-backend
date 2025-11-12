# Dockerfile — for Python 3.11 + gevent + flask-socketio
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install OS deps required by OpenCV and some Python wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    ffmpeg \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (cache optimization)
COPY requirements.txt /app/requirements.txt

# Upgrade pip tooling and install python deps (prefer binary wheels)
RUN python -m pip install --upgrade pip setuptools wheel \
 && pip install --no-cache-dir --prefer-binary -r requirements.txt

# Copy application code
COPY . /app

# Expose the port (container internal)
ENV PORT=5000
EXPOSE 5000

# Use gunicorn with gevent worker (matches your current reqs)
CMD ["gunicorn", "-k", "gevent", "-w", "1", "server:app", "-b", "0.0.0.0:5000"]