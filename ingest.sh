#!/bin/bash

# Convenient wrapper script for running the ingestion pipeline
# Automatically starts westbot Qdrant if needed

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
WESTBOT_DIR="$HOME/westbot"
CONTAINER_NAME="westbot-qdrant"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Qdrant is running
check_qdrant() {
    if docker ps | grep -q "$CONTAINER_NAME"; then
        return 0
    else
        return 1
    fi
}

# Start Qdrant if needed
ensure_qdrant() {
    if check_qdrant; then
        echo -e "${GREEN}✓${NC} Qdrant is running"
    else
        echo -e "${YELLOW}⚠${NC} Qdrant is not running. Starting it now..."
        if [ -d "$WESTBOT_DIR" ]; then
            cd "$WESTBOT_DIR" && docker-compose up -d qdrant
            sleep 2
            if check_qdrant; then
                echo -e "${GREEN}✓${NC} Qdrant started successfully"
            else
                echo -e "${RED}✗${NC} Failed to start Qdrant"
                exit 1
            fi
        else
            echo -e "${RED}✗${NC} Westbot directory not found at $WESTBOT_DIR"
            echo "Please start Qdrant manually or update WESTBOT_DIR in this script"
            exit 1
        fi
    fi
}

# Check if virtual environment is activated
check_venv() {
    if [ -z "$VIRTUAL_ENV" ]; then
        echo -e "${YELLOW}⚠${NC} Virtual environment not activated"
        echo "Run: source venv/bin/activate"
        exit 1
    fi
}

# Main
main() {
    cd "$SCRIPT_DIR"

    echo "================================================"
    echo "Web Ingestion Pipeline"
    echo "================================================"
    echo ""

    # Check virtual environment
    check_venv

    # Ensure Qdrant is running
    ensure_qdrant

    echo ""
    echo "Running pipeline..."
    echo "================================================"
    echo ""

    # Run the pipeline with all provided arguments
    python main.py "$@"
}

# Show usage if no arguments
if [ $# -eq 0 ]; then
    echo "Usage: $0 [OPTIONS] <URL1> [URL2 ...]"
    echo ""
    echo "Examples:"
    echo "  $0 https://example.com"
    echo "  $0 https://example.com https://another-site.com"
    echo "  $0 --file urls.txt"
    echo ""
    echo "Options:"
    echo "  --file, -f    File containing URLs (one per line)"
    echo "  --config, -c  Path to config file"
    echo "  --help, -h    Show help"
    echo ""
    exit 0
fi

main "$@"
