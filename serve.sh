#!/bin/bash
# Simple HTTP server to view the e-ink display in a browser

PORT=8000

echo "=========================================="
echo "Magic Mirror - Browser Display Viewer"
echo "=========================================="
echo ""
echo "Starting local web server on port $PORT..."
echo ""

# Check if port is already in use
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "⚠️  Port $PORT is already in use!"
    echo ""
    read -p "Kill existing process and continue? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        lsof -ti:$PORT | xargs kill -9
        echo "✓ Killed existing process"
    else
        echo "Exiting..."
        exit 1
    fi
fi

cd "$(dirname "$0")"

echo "📡 Server is running!"
echo ""
echo "Open in your browser:"
echo "  → http://localhost:$PORT/viewer.html"
echo ""
echo "Or from another device on your network:"
LOCAL_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || hostname -I | awk '{print $1}')
if [ ! -z "$LOCAL_IP" ]; then
    echo "  → http://$LOCAL_IP:$PORT/viewer.html"
    echo ""
fi
echo "Press Ctrl+C to stop the server"
echo "=========================================="
echo ""

# Start Python HTTP server
if command -v python3 &> /dev/null; then
    python3 -m http.server $PORT
elif command -v python &> /dev/null; then
    python -m http.server $PORT
else
    echo "Error: Python not found. Please install Python 3."
    exit 1
fi
