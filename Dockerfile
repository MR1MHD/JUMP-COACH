FROM python:3.11-slim

# Install ffmpeg (required by frames.py for video processing)
RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the source code
COPY src/ ./src/

# Create the outputs directory structure
RUN mkdir -p outputs/baselines outputs/ml_logs outputs/uploaded_videos

# Set the Python path so imports work
ENV PYTHONPATH=/app/src

# Expose the API port
EXPOSE 7999

# Run the app
CMD ["python", "-m", "jumpcoach_app.main"]
