# Telegram Health Checker Bot

A simple Telegram bot built with aiogram that monitors URLs and sends notifications when they're down. The bot tracks uptime percentages and stores all check results in a PostgreSQL database.

## Features

- ✅ Add URLs to track (just send a URL or use `/add`)
- 📋 List all your tracked URLs with uptime percentages
- ⏱️ Configurable check intervals per URL (default: 60 seconds)
- 📊 View detailed status and check history
- 📈 Calculate uptime percentage per URL
- 🔔 Automatic failure notifications to configured chats/groups/channels
- 🔒 User isolation - each user only sees their own URLs

## Requirements

- Python 3.10+
- PostgreSQL database
- Telegram Bot Token (get from [@BotFather](https://t.me/BotFather))

## Installation

1. Clone or download this repository

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Create a `.env` file from the example:
```bash
cp .env.example .env
```

6. Edit `.env` and fill in your configuration:
   - `BOT_TOKEN`: Your Telegram bot token
   - `DB_HOST`: PostgreSQL host (IP or hostname)
   - `DB_PORT`: PostgreSQL port (default: 5432)
   - `DB_NAME`: Database name
   - `DB_USER`: Database user
   - `DB_PASSWORD`: Database password

7. Ensure your PostgreSQL database is accessible and the user has permissions to create tables.

## Database Schema

The bot will automatically create the following tables:

- **urls**: Stores tracked URLs with user ownership, intervals, and notification settings
- **health_checks**: Records all health check results (status codes, response times, success/failure)
- **check_failures**: Tracks consecutive failures for notification management

## Usage

### Run locally

1. Start the bot:
```bash
python main.py
```

2. Find your bot on Telegram and send `/start` to see available commands.

### Run on a server (systemd)

To run the bot as a systemd service (e.g. on a Linux server) with auto-restart and logging:

- See **[deploy/README.md](deploy/README.md)** for full setup.
- Use the unit file **`deploy/telegram-healthchecker.service`** and the control script **`deploy/start.sh`** to install, start, stop, and view logs.

Quick reference from the `deploy` directory:

```bash
./start.sh install   # install the systemd service
./start.sh enable     # start on boot (optional)
./start.sh start      # start the bot
./start.sh logs       # follow logs
```

### Run with Docker

You can run the bot in a container. Either use an existing MySQL/MariaDB or start everything with Docker Compose.

**Option A: Bot only (external database)**

Build and run (set env vars or use a `.env` file in the same directory):

```bash
docker build -t telegram-healthchecker .
docker run --env-file .env -d --name healthchecker telegram-healthchecker
```

**Option B: Bot + MariaDB with Docker Compose**

```bash
cp .env.example .env
# Edit .env: set BOT_TOKEN. For DB_* use DB_NAME=healthchecker, DB_USER=healthchecker, DB_PASSWORD=healthchecker (or override in docker-compose.yml)
docker compose up -d
```

Compose starts MariaDB and the bot; the bot waits for the database to be ready. Logs: `docker compose logs -f bot`.

## Commands

- `/start` - Show welcome message and available commands
- `/add <url>` - Add a URL to track (e.g., `/add https://example.com`)
- `/list` - List all your tracked URLs with uptime percentages
- `/remove <id>` - Remove a URL by its ID
- `/interval <id> <seconds>` - Set check interval for a URL (minimum 10 seconds)
- `/notify <id> <chat_id>` - Set notification destination (chat/group/channel ID)
- `/status <id>` - Show detailed status and recent check history for a URL
- `/uptime <id>` - Show uptime percentage for a URL

You can also just send a URL as a message to add it!

## Examples

### Adding a URL
```
/add https://api.example.com/health
```
or just send:
```
https://api.example.com/health
```

### Setting notification destination
```
/notify 1 -1001234567890
```
(Use negative numbers for groups/channels)

### Setting check interval
```
/interval 1 120
```
(Check every 120 seconds)

## How It Works

1. The bot runs two concurrent services:
   - **Telegram Bot**: Handles user commands and messages
   - **Health Checker**: Periodically checks all active URLs

2. For each URL:
   - HTTP GET request is made
   - Status code 200 = success, anything else = failure
   - Results are stored in the database
   - On failure, notification is sent to configured chat (if set)

3. Uptime percentage is calculated as: `(successful_checks / total_checks) * 100`

4. Notifications are rate-limited to avoid spam (max once per 5 minutes per URL)

## Notes

- Default check interval is 60 seconds (1 minute)
- Minimum check interval is 10 seconds
- Notifications default to the chat where the URL was added
- Each user can only see and manage their own URLs
- The bot uses async/await for efficient concurrent operations

## Troubleshooting

- **Database connection errors**: Check your PostgreSQL credentials and network connectivity
- **Bot not responding**: Verify your BOT_TOKEN is correct
- **No notifications**: Ensure notification_chat_id is set using `/notify` command
- **URLs not being checked**: Verify the URL is active and the bot is running

## License

This project is provided as-is for personal use.
