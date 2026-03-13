# Using Westbot Qdrant Instance

This guide explains how to use the existing Qdrant instance from your westbot project instead of spinning up a new one.

## Westbot Qdrant Configuration

Your westbot Qdrant is configured with:
- **Container name**: `westbot-qdrant`
- **Ports**: 6333 (HTTP), 6334 (gRPC)
- **Data volume**: `~/westbot/qdrant_data`
- **Network**: `westbot-network`

## Option 1: Start Westbot Qdrant (Recommended)

Simply start the westbot Qdrant before running the ingestion pipeline:

```bash
# Navigate to westbot directory
cd ~/westbot

# Start Qdrant (and any other westbot services)
docker-compose up -d qdrant

# Verify it's running
docker ps | grep westbot-qdrant
```

Then run your ingestion pipeline:

```bash
cd ~/web-ingestion-pipeline
python main.py https://example.com
```

The pipeline is already configured to connect to `localhost:6333`, so it will automatically use your westbot Qdrant instance.

## Option 2: Use Helper Script

Use the provided helper script to automatically start westbot Qdrant:

```bash
cd ~/web-ingestion-pipeline
./start_westbot_qdrant.sh
python main.py https://example.com
```

## Stopping Westbot Qdrant

When you're done:

```bash
cd ~/westbot
docker-compose stop qdrant

# Or stop all westbot services
docker-compose down
```

## Benefits of Using Westbot Qdrant

- **Shared data**: All your ingested web pages will be accessible from both westbot and this pipeline
- **No duplicate services**: No need to run multiple Qdrant instances
- **Persistent storage**: Data is stored in `~/westbot/qdrant_data`
- **Same collection**: Both projects can access the same `web_pages` collection

## Collection Management

You can use different collections to keep data separate:

Edit `config/config.yaml`:

```yaml
# Use a different collection name
collection_name: web_ingestion  # instead of web_pages
```

Or keep using `web_pages` if you want westbot to have access to the ingested content.

## Checking Connection

Verify the connection:

```bash
# Run setup test
python test_setup.py

# Or check directly
curl http://localhost:6333/collections
```

## Troubleshooting

**Container not running?**
```bash
docker ps -a | grep westbot-qdrant
cd ~/westbot && docker-compose up -d qdrant
```

**Port conflict?**
```bash
# Check what's using port 6333
lsof -i :6333
```

**Need to use a different port?**

Edit `config/config.yaml`:
```yaml
qdrant_port: 6333  # Change if needed
```
