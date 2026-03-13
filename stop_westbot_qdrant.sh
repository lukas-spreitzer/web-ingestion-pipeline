#!/bin/bash

# Helper script to stop westbot Qdrant instance

WESTBOT_DIR="$HOME/westbot"
CONTAINER_NAME="westbot-qdrant"

echo "================================================"
echo "Stopping Westbot Qdrant Instance"
echo "================================================"

# Check if container is running
if ! docker ps | grep -q "$CONTAINER_NAME"; then
    echo "ℹ Qdrant is not currently running"
    exit 0
fi

echo "Stopping Qdrant container..."
cd "$WESTBOT_DIR" && docker-compose stop qdrant

# Verify it's stopped
if ! docker ps | grep -q "$CONTAINER_NAME"; then
    echo ""
    echo "✓ Qdrant stopped successfully"
    echo ""
    echo "To start again, run:"
    echo "  ./start_westbot_qdrant.sh"
else
    echo ""
    echo "❌ Error: Failed to stop Qdrant"
    exit 1
fi
