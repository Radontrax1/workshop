#!/bin/bash

# Steam Workshop Downloader Startup Script

echo "Starting Steam Workshop Downloader..."

# Check if steamcmd exists, download if not
if [ ! -f "steamcmd.sh" ]; then
    echo "Downloading steamcmd..."
    curl -sqL "https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz" | tar zxvf -
fi

# Make steamcmd executable
chmod +x steamcmd.sh

# Check if Python dependencies are installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "Installing Python dependencies..."
    pip3 install -r requirements.txt
fi

# Create downloads directory
mkdir -p static/downloads

echo "Starting web server..."
echo "Access the web interface at: http://localhost:8081"
echo "Or use the public URL if deployed"

# Start the application
python3 app.py