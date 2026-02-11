#!/bin/bash

# Arcord Server Startup Script

echo "╔═══════════════════════════════════════════╗"
echo "║         Starting Arcord Server            ║"
echo "╚═══════════════════════════════════════════╝"
echo ""

# Navigate to server directory
cd "$(dirname "$0")/server"

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install Python 3.7 or higher"
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Using Python version: $python_version"
echo ""

# Start the server
python3 server.py
