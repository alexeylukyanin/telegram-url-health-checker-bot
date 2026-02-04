# Deployment Files

This directory contains files for deploying the Telegram Health Checker Bot as a systemd service.

## Files

- `telegram-healthchecker.service` - Systemd service configuration file
- `start.sh` - Control script for managing the systemd service

## Setup Instructions

### 1. Verify Service File Paths

The service file is pre-configured for Jenkins workspace at `/var/lib/jenkins/workspace/health_checker`.

If deploying to a different location, edit `telegram-healthchecker.service` and update:
- `User=root` - User that will run the bot (currently set to root)
- `Group=root` - Group for the user
- `WorkingDirectory=/var/lib/jenkins/workspace/health_checker` - Project directory path
- `ExecStart=/var/lib/jenkins/workspace/health_checker/venv/bin/python /var/lib/jenkins/workspace/health_checker/main.py` - Python executable and script path

### 2. Install the Service

```bash
cd deploy
./start.sh install
```

This will:
- Copy the service file to `/etc/systemd/system/`
- Reload systemd daemon

### 3. Verify the Installed Service File

```bash
sudo nano /etc/systemd/system/telegram-healthchecker.service
```

The paths should already be correct for `/var/lib/jenkins/workspace/health_checker`. If you need to change them, edit here and then run:
```bash
sudo systemctl daemon-reload
```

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

- The service is configured for Jenkins workspace: `/var/lib/jenkins/workspace/health_checker`
- The service runs as `root` user (change if needed)
- The service will automatically restart if it crashes (up to 5 times in 200 seconds)
- Logs are managed by systemd journald
- Make sure the .env file exists in the project root directory (`/var/lib/jenkins/workspace/health_checker/.env`)
- After installing, you still need to run `sudo systemctl daemon-reload` if you edit the installed service file
