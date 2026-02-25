#!/bin/bash
# Automated test script for Magic Mirror
# This script sets up the environment and runs the application for manual testing

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

cd "$(dirname "$0")"

echo -e "${BLUE}=========================================="
echo "Magic Mirror - Automated Test Script"
echo -e "==========================================${NC}"
echo ""

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a file exists
check_file() {
    if [ ! -f "$1" ]; then
        echo -e "${RED}✗ Missing: $1${NC}"
        return 1
    else
        echo -e "${GREEN}✓ Found: $1${NC}"
        return 0
    fi
}

# Step 1: Check prerequisites
echo -e "${BLUE}[1/6] Checking prerequisites...${NC}"
if ! command_exists python3; then
    echo -e "${RED}Error: python3 not found. Please install Python 3.7+${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python 3 found: $(python3 --version)${NC}"

if ! command_exists pip3; then
    echo -e "${RED}Error: pip3 not found. Please install pip${NC}"
    exit 1
fi
echo -e "${GREEN}✓ pip3 found${NC}"
echo ""

# Step 2: Install/update dependencies
echo -e "${BLUE}[2/6] Installing dependencies...${NC}"
pip3 install -q -r requirements.txt 2>&1 | grep -v "already satisfied" || true
echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

# Step 3: Check configuration files
echo -e "${BLUE}[3/6] Checking configuration files...${NC}"

# Check for config.yaml
if [ ! -f "config.yaml" ]; then
    if [ -f "mirror/config.yaml.example" ]; then
        echo -e "${YELLOW}⚠ config.yaml not found, creating from example...${NC}"
        cp mirror/config.yaml.example config.yaml
        echo -e "${YELLOW}⚠ PLEASE EDIT config.yaml with your settings!${NC}"
        echo ""
        echo "Required fields:"
        echo "  - timezone (e.g., 'America/New_York')"
        echo "  - calendar_id (your Gmail address)"
        echo "  - sheet_id (from Google Sheets URL)"
        echo ""
        read -p "Press Enter after editing config.yaml (Ctrl+C to cancel)..."
    else
        echo -e "${RED}Error: config.yaml.example not found${NC}"
        exit 1
    fi
fi
check_file "config.yaml"

# Check for credentials.json
if ! check_file "credentials.json"; then
    echo ""
    echo -e "${YELLOW}⚠ credentials.json not found!${NC}"
    echo ""
    echo "To get credentials:"
    echo "  1. Go to: https://console.cloud.google.com/"
    echo "  2. Create a project"
    echo "  3. Enable Google Calendar API and Google Sheets API"
    echo "  4. Create OAuth 2.0 credentials (Desktop App)"
    echo "  5. Download as credentials.json to this directory"
    echo ""
    read -p "Press Enter after adding credentials.json (Ctrl+C to cancel)..."

    if ! check_file "credentials.json"; then
        echo -e "${RED}Error: credentials.json still not found${NC}"
        exit 1
    fi
fi
echo ""

# Step 4: Clean up old test artifacts
echo -e "${BLUE}[4/6] Cleaning up old test files...${NC}"
rm -f test_*.png preview.png
rm -f mirror.log
echo -e "${GREEN}✓ Cleaned up old test files${NC}"
echo ""

# Step 5: Run the application in test mode
echo -e "${BLUE}[5/6] Running application in test mode...${NC}"
echo -e "${YELLOW}This will:"
echo "  - Authenticate with Google (browser may open)"
echo "  - Fetch calendar events and chores"
echo "  - Generate a preview image"
echo -e "${NC}"
echo ""

TEST_OUTPUT="test_manual_$(date +%Y%m%d_%H%M%S).png"

# Run with detailed output
if python3 -m mirror.main --simulate --preview "$TEST_OUTPUT"; then
    echo ""
    echo -e "${GREEN}✓ Application ran successfully!${NC}"
    echo ""

    # Step 6: Display results
    echo -e "${BLUE}[6/6] Test Results${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    if [ -f "$TEST_OUTPUT" ]; then
        echo -e "${GREEN}✓ Preview image created: $TEST_OUTPUT${NC}"

        # Try to open the image
        if command_exists open; then
            # macOS
            open "$TEST_OUTPUT"
            echo -e "${GREEN}✓ Opened preview in default viewer${NC}"
        elif command_exists xdg-open; then
            # Linux
            xdg-open "$TEST_OUTPUT"
            echo -e "${GREEN}✓ Opened preview in default viewer${NC}"
        elif command_exists feh; then
            # Linux with feh
            feh "$TEST_OUTPUT" &
            echo -e "${GREEN}✓ Opened preview with feh${NC}"
        else
            echo -e "${YELLOW}⚠ Could not auto-open image. Please open manually: $TEST_OUTPUT${NC}"
        fi
    fi

    if [ -f "mirror.log" ]; then
        echo ""
        echo -e "${BLUE}Last 10 log lines:${NC}"
        echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
        tail -10 mirror.log
        echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    fi

    if [ -f "cache.json" ]; then
        echo -e "${GREEN}✓ Cache file created (offline mode will work)${NC}"
    fi

    echo ""
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}✓ TEST COMPLETE!${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "Next steps:"
    echo "  • Review the preview image: $TEST_OUTPUT"
    echo "  • Run again: ./test.sh"
    echo "  • Test with 2 chores: Edit config.yaml, set chores_per_day: 2"
    echo "  • View full logs: tail -f mirror.log"
    echo "  • Run on hardware: python3 -m mirror.main"
    echo ""

else
    echo ""
    echo -e "${RED}✗ Application failed to run${NC}"
    echo ""
    echo -e "${YELLOW}Check the error messages above.${NC}"
    echo ""
    echo "Common issues:"
    echo "  • Wrong calendar_id in config.yaml"
    echo "  • Wrong sheet_id in config.yaml"
    echo "  • Google APIs not enabled"
    echo "  • Invalid credentials.json"
    echo ""
    echo "View logs for details:"
    echo "  tail -f mirror.log"
    echo ""
    exit 1
fi
