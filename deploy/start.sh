#!/bin/bash
# Telegram Health Checker Bot - Systemd Control Script

SERVICE_NAME="telegram-healthchecker"

case "$1" in
    start)
        echo "Starting $SERVICE_NAME..."
        sudo systemctl start $SERVICE_NAME
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    stop)
        echo "Stopping $SERVICE_NAME..."
        sudo systemctl stop $SERVICE_NAME
        ;;
    restart)
        echo "Restarting $SERVICE_NAME..."
        sudo systemctl restart $SERVICE_NAME
        sudo systemctl status $SERVICE_NAME --no-pager
        ;;
    status)
        sudo systemctl status $SERVICE_NAME
        ;;
    logs)
        echo "Showing logs (Ctrl+C to exit)..."
        sudo journalctl -u $SERVICE_NAME -f
        ;;
    enable)
        echo "Enabling $SERVICE_NAME to start on boot..."
        sudo systemctl enable $SERVICE_NAME
        ;;
    disable)
        echo "Disabling $SERVICE_NAME from starting on boot..."
        sudo systemctl disable $SERVICE_NAME
        ;;
    install)
        echo "Installing systemd service..."
        SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
        SERVICE_FILE="$SCRIPT_DIR/telegram-healthchecker.service"
        
        if [ ! -f "$SERVICE_FILE" ]; then
            echo "Error: telegram-healthchecker.service not found in $SCRIPT_DIR"
            exit 1
        fi
        
        sudo cp "$SERVICE_FILE" /etc/systemd/system/
        sudo systemctl daemon-reload
        echo "Service installed. Don't forget to:"
        echo "  1. Edit /etc/systemd/system/telegram-healthchecker.service with correct paths and user"
        echo "  2. Run './start.sh enable' to enable auto-start on boot"
        echo "  3. Run './start.sh start' to start the service"
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|logs|enable|disable|install}"
        echo ""
        echo "Commands:"
        echo "  install  - Copy service file to /etc/systemd/system/ and reload systemd"
        echo "  enable   - Enable service to start on boot"
        echo "  disable  - Disable service from starting on boot"
        echo "  start    - Start the service"
        echo "  stop     - Stop the service"
        echo "  restart  - Restart the service"
        echo "  status   - Show service status"
        echo "  logs     - Show and follow service logs"
        exit 1
        ;;
esac
