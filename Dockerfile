# Telegram Health Checker Bot
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY main.py .
COPY bot.py .
COPY checker.py .
COPY config.py .
COPY database.py .

# Run the bot
CMD ["python", "main.py"]
