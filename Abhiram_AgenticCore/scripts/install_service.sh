#!/usr/bin/env bash
#
# install_service.sh
#
# Installs AgenticOS Core as a systemd service
# and enables automatic startup on boot.
#

set -euo pipefail

# ============================================================
# Configuration
# ============================================================

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

INSTALL_DIR="/opt/AgenticOS"

SERVICE_NAME="agentic-core"

UNIT_FILE="agentic-core.service"

SYSTEMD_DIR="/etc/systemd/system"

# ============================================================
# Root Check
# ============================================================

if [[ "$EUID" -ne 0 ]]; then
    echo "❌ Please run this script with sudo."
    exit 1
fi

echo "==============================================="
echo " Installing AgenticOS Core"
echo "==============================================="

# ============================================================
# Verify Project Structure
# ============================================================

echo "[1/7] Verifying project structure..."

required_dirs=(
    "source"
    "configs"
    "systemd"
)

for dir in "${required_dirs[@]}"; do
    if [[ ! -d "$PROJECT_ROOT/$dir" ]]; then
        echo "❌ Missing directory: $dir"
        exit 1
    fi
done

if [[ ! -f "$PROJECT_ROOT/systemd/$UNIT_FILE" ]]; then
    echo "❌ Missing systemd unit file."
    exit 1
fi

echo "✔ Project structure verified."

# ============================================================
# Create Installation Directory
# ============================================================

echo "[2/7] Creating installation directory..."

mkdir -p "$INSTALL_DIR"

# ============================================================
# Copy Project Files
# ============================================================

echo "[3/7] Copying project files..."

rm -rf "$INSTALL_DIR/source"
rm -rf "$INSTALL_DIR/configs"

cp -r "$PROJECT_ROOT/source" "$INSTALL_DIR/"
cp -r "$PROJECT_ROOT/configs" "$INSTALL_DIR/"

mkdir -p "$INSTALL_DIR/logs"

echo "✔ Files copied."

# ============================================================
# Install systemd Service
# ============================================================

echo "[4/7] Installing systemd service..."

cp "$PROJECT_ROOT/systemd/$UNIT_FILE" \
   "$SYSTEMD_DIR/$UNIT_FILE"

echo "✔ Service installed."

# ============================================================
# Reload systemd
# ============================================================

echo "[5/7] Reloading systemd..."

systemctl daemon-reload

# ============================================================
# Enable Service
# ============================================================

echo "[6/7] Enabling auto startup..."

systemctl enable "$SERVICE_NAME"

# ============================================================
# Start Service
# ============================================================

echo "[7/7] Starting service..."

systemctl restart "$SERVICE_NAME"

sleep 3

if systemctl is-active --quiet "$SERVICE_NAME"; then

    echo
    echo "==============================================="
    echo " AgenticOS Installed Successfully"
    echo "==============================================="

    echo "Service Name : $SERVICE_NAME"
    echo "Install Path : $INSTALL_DIR"

    echo
    echo "Useful Commands"
    echo "-----------------------------------------------"

    echo "Service Status"
    echo "sudo systemctl status $SERVICE_NAME"

    echo
    echo "Follow Logs"
    echo "sudo journalctl -u $SERVICE_NAME -f"

    echo
    echo "Health Status"
    echo "cat $INSTALL_DIR/logs/health.json"

    echo
    echo "Restart Service"
    echo "sudo systemctl restart $SERVICE_NAME"

    echo
    echo "Stop Service"
    echo "sudo systemctl stop $SERVICE_NAME"

    echo
    echo "==============================================="

else

    echo
    echo "❌ Service failed to start."
    echo

    systemctl status "$SERVICE_NAME" --no-pager

    exit 1

fi
