#!/bin/bash

# Helper script to start westbot Qdrant instance

WESTBOT_DIR="$HOME/westbot"
CONTAINER_NAME="westbot-qdrant"

echo "================================================"
echo "Starting Westbot Qdrant Instance"
echo "================================================"

# Check if westbot directory exists
if [ ! -d "$WESTBOT_DIR" ]; then
    echo "❌ Error: westbot directory not found at $WESTBOT_DIR"
    exit 1
fi

# Check if container is already running
if docker ps | grep -q "$CONTAINER_NAME"; then
    echo "✓ Qdrant is already running"
    echo ""
    docker ps | grep "$CONTAINER_NAME"
    echo ""
    echo "You can now run the ingestion pipeline:"
    echo "  python main.py https://example.com"
    exit 0
fi

# Check if container exists but is stopped
if docker ps -a | grep -q "$CONTAINER_NAME"; then
    echo "Starting existing Qdrant container..."
    cd "$WESTBOT_DIR" && docker-compose start qdrant
else
    echo "Creating and starting Qdrant container..."
    cd "$WESTBOT_DIR" && docker-compose up -d qdrant
fi

# Wait a moment for startup
sleep 2

# Verify it's running
if docker ps | grep -q "$CONTAINER_NAME"; then
    echo ""
    echo "✓ Qdrant is running successfully!"
    echo ""
    echo "Container details:"
    docker ps | grep "$CONTAINER_NAME"
    echo ""
    echo "Access Qdrant dashboard: http://localhost:6333/dashboard"
    echo ""
    echo "You can now run the ingestion pipeline:"
    echo "  python main.py https://example.com"
else
    echo ""
    echo "❌ Error: Failed to start Qdrant"
    echo "Check logs with: cd $WESTBOT_DIR && docker-compose logs qdrant"
    exit 1
fi
