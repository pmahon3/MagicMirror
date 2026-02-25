#!/bin/bash
# Magic Mirror convenience script

cd "$(dirname "$0")"

case "$1" in
    "update")
        # Update the display
        python3 -m mirror.main
        ;;
    "simulate")
        # Simulate without hardware
        python3 -m mirror.main --simulate
        ;;
    "preview")
        # Generate preview image
        python3 -m mirror.main --simulate --preview preview.png
        echo "Preview saved to preview.png"
        ;;
    "clear")
        # Clear the display
        python3 -m mirror.main --clear
        ;;
    "test")
        # Test in simulation mode with preview
        python3 -m mirror.main --simulate --preview test_preview.png
        echo "Test preview saved to test_preview.png"
        ;;
    "logs")
        # View logs
        if [ -f "mirror.log" ]; then
            tail -f mirror.log
        else
            echo "No log file found. Has the application run yet?"
        fi
        ;;
    "status")
        # Check systemd service status
        systemctl status magic-mirror.timer
        systemctl status magic-mirror.service
        ;;
    *)
        echo "Magic Mirror Control Script"
        echo ""
        echo "Usage: ./run.sh [command]"
        echo ""
        echo "Commands:"
        echo "  update     - Update the display now"
        echo "  simulate   - Run in simulation mode (no hardware)"
        echo "  preview    - Generate preview image (preview.png)"
        echo "  clear      - Clear the display"
        echo "  test       - Test run with preview"
        echo "  logs       - View application logs"
        echo "  status     - Check service status"
        echo ""
        exit 1
        ;;
esac
