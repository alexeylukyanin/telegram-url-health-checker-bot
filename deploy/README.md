# Deployment Files

This directory contains files for deploying the Telegram Health Checker Bot as a systemd service.

## Files

- `telegram-healthchecker.service` - Systemd service configuration file
- `start.sh` - Control script for managing the systemd service

## Setup Instructions

### 1. Edit the Service File

Before installing, edit `telegram-healthchecker.service` and update:

- `User=your_username` - Replace with the user that will run the bot
- `Group=your_group` - Replace with the user's group
- `WorkingDirectory=/path/to/TelegramHealthCheckerBot` - Full path to project directory
- `ExecStart=/path/to/TelegramHealthCheckerBot/venv/bin/python` - Full path to Python in venv

### 2. Install the Service

```bash
cd deploy
./start.sh install
```

This will:
- Copy the service file to `/etc/systemd/system/`
- Reload systemd daemon

### 3. Edit the Installed Service File (if needed)

```bash
sudo nano /etc/systemd/system/telegram-healthchecker.service
```

Make sure all paths are correct!

### 4. Enable Auto-Start (Optional)

```bash
./start.sh enable
```

This makes the service start automatically on system boot.

### 5. Start the Service

```bash
./start.sh start
```

## Usage

```bash
# Start the service
./start.sh start

# Stop the service
./start.sh stop

# Restart the service
./start.sh restart

# Check status
./start.sh status

# View logs (live)
./start.sh logs

# Enable auto-start on boot
./start.sh enable

# Disable auto-start on boot
./start.sh disable
```

## Viewing Logs

The service logs to systemd journal. View logs with:

```bash
# Follow logs in real-time
sudo journalctl -u telegram-healthchecker -f

# View last 100 lines
sudo journalctl -u telegram-healthchecker -n 100

# View logs since today
sudo journalctl -u telegram-healthchecker --since today
```

## Troubleshooting

1. **Service won't start**: Check the service file paths are correct
2. **Permission denied**: Make sure the user has access to the project directory and .env file
3. **Database connection errors**: Verify database credentials in .env file
4. **Python not found**: Check the ExecStart path points to the correct Python in venv

## Notes

- The service will automatically restart if it crashes (up to 5 times in 200 seconds)
- Logs are managed by systemd journald
- Make sure the .env file exists in the project root directory
