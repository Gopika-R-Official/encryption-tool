# Start from an official lightweight Python image
# "slim" means minimal size — no unnecessary packages
FROM python:3.11-slim

# Set the working directory inside the container
# All commands from here run inside /app
WORKDIR /app

# Copy requirements first — Docker caches this layer
# If requirements don't change, Docker skips reinstalling on rebuild
COPY requirements.txt .

# Install dependencies inside the container
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your project files into the container
COPY encryptor.py .
COPY config.json .

# This is the default command when the container runs
# It shows usage instructions if no arguments are given
ENTRYPOINT ["python", "encryptor.py"]