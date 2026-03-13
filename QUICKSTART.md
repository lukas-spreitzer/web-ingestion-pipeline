# Quick Start Guide

Get the pipeline running in 5 minutes.

## 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt

# Install Playwright browsers (required by Crawl4AI)
playwright install
```

## 2. Start Qdrant

**Option A: Use Existing Westbot Qdrant (Recommended)**

```bash
# Start westbot Qdrant using helper script
./start_westbot_qdrant.sh

# Or manually
cd ~/westbot && docker-compose up -d qdrant
```

**Option B: Start Standalone Qdrant**

```bash
docker run -d -p 6333:6333 -v $(pwd)/qdrant_storage:/qdrant/storage qdrant/qdrant
```

See [USE_WESTBOT_QDRANT.md](USE_WESTBOT_QDRANT.md) for more details.

## 3. Configure API Key

```bash
# Copy env template
cp .env.example .env

# Edit .env and add your OpenAI API key
echo "OPENAI_API_KEY=sk-your-key-here" > .env
```

## 4. Run the Pipeline

```bash
# Process a single URL
python main.py https://example.com

# Process multiple URLs
python main.py https://example.com https://another-site.com

# Process URLs from a file
python main.py --file examples/sample_urls.txt
```

## 5. Check the Results

- **Raw HTML**: `data/raw/*.html`
- **Processed Markdown**: `data/processed/*.md`
- **Chunks**: `data/chunks/*_*.md`
- **Logs**: `logs/pipeline.log`

## 6. Query Qdrant

You can query the vector database using the Qdrant web UI:

```bash
# Access the dashboard
open http://localhost:6333/dashboard
```

Or use the Python client:

```python
from qdrant_client import QdrantClient

client = QdrantClient(host="localhost", port=6333)

# Search for similar content
results = client.search(
    collection_name="web_pages",
    query_vector=your_query_embedding,
    limit=5
)
```

## Troubleshooting

**Qdrant not running?**
```bash
docker ps | grep qdrant
```

**Missing API key?**
```bash
cat .env
```

**Crawl4AI issues?**
```bash
playwright install chromium
```

## Next Steps

- Customize `config/config.yaml` for your needs
- Modify `src/embedder.py` to use different embedding models
- Build a RAG application on top of the indexed content
- Scale Qdrant for production use

Happy ingesting!
