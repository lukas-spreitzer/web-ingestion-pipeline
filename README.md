# Web Ingestion Pipeline

A modular Python pipeline for scraping web pages, converting them to Markdown, chunking content, generating embeddings, and storing them in a Qdrant vector database.

## Features

- **Advanced Web Scraping** using Crawl4AI with full JavaScript rendering
- **Dynamic Content Support** - Handles CMS content, lazy loading, and infinite scroll
- **JavaScript Execution** - Custom JS code execution for complex sites
- **Browser Automation** - Full browser control (Chromium/Firefox/WebKit)
- **Screenshot Capture** - Debug what the browser actually sees
- HTML to Markdown conversion with automatic cleanup
- Metadata extraction (URL, title, SHA1 hash, timestamps)
- Semantic text chunking (~1,000 characters per chunk)
- Embedding generation (OpenAI)
- Vector storage in Qdrant
- Deduplication via SHA1 hashing
- Comprehensive logging

## Architecture

The pipeline consists of modular components:

1. **Fetch** (`src/fetch.py`) - Scrapes web pages using Crawl4AI
2. **Normalize** (`src/normalize.py`) - Converts HTML to clean Markdown
3. **Metadata** (`src/metadata.py`) - Extracts page metadata and computes hashes
4. **Writer** (`src/markdown_writer.py`) - Saves Markdown with YAML front matter
5. **Chunker** (`src/chunker.py`) - Splits content into semantic chunks
6. **Embedder** (`src/embedder.py`) - Generates embeddings and inserts into Qdrant
7. **Pipeline** (`src/pipeline.py`) - Orchestrates the entire workflow

## Prerequisites

- Python 3.11+
- Docker (for Qdrant)
- OpenAI API key

## Installation

### 1. Clone the repository

```bash
cd web-ingestion-pipeline
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up Qdrant with Docker (Skip when using an existing vector db)

**Option A: Using Docker Compose (Recommended)**

```bash
docker-compose up -d
```

**Option B: Using Docker CLI**

```bash
docker run -d -p 6333:6333 -v $(pwd)/qdrant_storage:/qdrant/storage qdrant/qdrant
```

This will:
- Run Qdrant on port 6333
- Persist data in `./qdrant_storage`
- Enable the Qdrant web UI at http://localhost:6333/dashboard

### 5. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-key-here
```

### 6. Configure the pipeline (optional)

Edit `config/config.yaml` to customize:
- Data directories
- Qdrant connection settings
- Embedding model and dimensions
- Chunk size and overlap
- Log levels

## Usage

### Basic Usage

Process a single URL:

```bash
python main.py https://example.com
```

Process multiple URLs:

```bash
python main.py https://example.com https://another-site.com
```

### Using a URL file

Create a file with URLs (one per line):

```bash
# urls.txt
https://example.com
https://another-site.com
# Comments start with #
```

Run the pipeline:

```bash
python main.py --file urls.txt
```

### Discovering all URLs on a site

Use the URL discovery tool to find all pages on a website:

```bash
# Discover all URLs on a site
python discover_urls.py https://example.com --max-depth 2

# Then ingest them all
python main.py --file discovered_urls.txt
```

See [URL_DISCOVERY.md](URL_DISCOVERY.md) for full documentation.

### Custom configuration

Use a custom config file:

```bash
python main.py --config /path/to/config.yaml https://example.com
```

### JavaScript-Loaded Content

The pipeline automatically handles websites that load content dynamically via JavaScript:
- ✅ Content Management Systems (WordPress, Drupal, Contentful, etc.)
- ✅ Lazy-loaded images and content
- ✅ Single-page applications (SPAs)
- ✅ Dynamic async content

**It just works:**

```bash
python main.py https://your-cms-site.com/article
```

No special configuration needed! The pipeline uses Crawl4AI's proven defaults:
- Full JavaScript rendering via Playwright
- Automatic image loading (`wait_for_images=True`)
- Popup/overlay removal (`remove_overlay_elements=True`)

For more details and troubleshooting, see [SIMPLE_USAGE.md](SIMPLE_USAGE.md).

## Output Structure

```
web-ingestion-pipeline/
├── data/
│   ├── raw/              # Raw HTML files
│   │   └── <uuid>.html
│   ├── processed/        # Markdown files with front matter
│   │   └── <uuid>.md
│   └── chunks/           # Individual chunk files
│       ├── <uuid>_0.md
│       ├── <uuid>_1.md
│       └── ...
├── logs/
│   └── pipeline.log      # Pipeline logs
└── qdrant_storage/       # Qdrant vector database
```

## Output Examples

### Processed Markdown

File: `data/processed/ee02f801-7191-4ca9-a16b-f73562e76f4d.md`

```markdown
---
id: ee02f801-7191-4ca9-a16b-f73562e76f4d
url: https://example.com/article
title: "Example Article Title"
date_scraped: '2025-12-05T10:30:00.123456'
version: 1
source_hash: a1b2c3d4e5f6
---

# Example Article Title

This is the main content of the article...
```

### Chunk File

File: `data/chunks/ee02f801-7191-4ca9-a16b-f73562e76f4d_0.md`

```markdown
---
id: ee02f801-7191-4ca9-a16b-f73562e76f4d
chunk: 0
url: https://example.com/article
source_file: ee02f801-7191-4ca9-a16b-f73562e76f4d.md
---

This is the first chunk of content...
```

## Qdrant Vector Storage

Each chunk is stored in Qdrant with:

```json
{
  "id": "ee02f801-7191-4ca9-a16b-f73562e76f4d_0",
  "vector": [0.123, 0.456, ...],
  "payload": {
    "page_id": "ee02f801-7191-4ca9-a16b-f73562e76f4d",
    "url": "https://example.com/article",
    "chunk_number": 0,
    "source_file": "ee02f801-7191-4ca9-a16b-f73562e76f4d.md",
    "content": "This is the first chunk..."
  }
}
```

## Deduplication

The pipeline uses SHA1 hashing to prevent duplicate processing:

- Each page's raw HTML is hashed
- Before processing, the hash is checked against previously processed pages
- Duplicate pages are automatically skipped

## Configuration

### config/config.yaml

```yaml
# Data directories
data_dir: ./data
raw_dir: ./data/raw
processed_dir: ./data/processed
chunks_dir: ./data/chunks

# Logging
log_file: ./logs/pipeline.log
log_level: INFO

# Qdrant configuration
qdrant_host: localhost
qdrant_port: 6333
collection_name: web_pages

# Embedding configuration
embedding_provider: openai
embedding_model: text-embedding-3-small
embedding_dimension: 1536

# Chunking configuration
chunk_size: 1000
chunk_overlap: 100

# Crawl4AI configuration
crawl_timeout: 30
```

## Logging

All operations are logged to `logs/pipeline.log`:

```
2025-12-05 10:30:00 - pipeline - INFO - Starting pipeline with 2 URLs
2025-12-05 10:30:01 - pipeline - INFO - Processing URL: https://example.com
2025-12-05 10:30:02 - pipeline - INFO - Fetching URL: https://example.com
2025-12-05 10:30:05 - pipeline - INFO - Saved raw HTML to /path/to/data/raw/uuid.html
2025-12-05 10:30:05 - pipeline - INFO - Converting HTML to Markdown
2025-12-05 10:30:06 - pipeline - INFO - Created 5 chunks
2025-12-05 10:30:10 - pipeline - INFO - Successfully inserted 5 points into Qdrant
2025-12-05 10:30:10 - pipeline - INFO - Successfully processed https://example.com (5 chunks)
```

## Troubleshooting

### Qdrant Connection Error

Ensure Qdrant is running:

```bash
docker ps | grep qdrant
```

If not running, start it:

```bash
docker run -d -p 6333:6333 -v $(pwd)/qdrant_storage:/qdrant/storage qdrant/qdrant
```

### OpenAI API Error

Verify your API key is set:

```bash
echo $OPENAI_API_KEY
```

If not set, ensure `.env` file exists and contains your key.

### Crawl4AI Installation Issues

Crawl4AI requires a browser. Install Playwright dependencies:

```bash
playwright install
```

## Development

### Project Structure

```
web-ingestion-pipeline/
├── config/
│   └── config.yaml
├── src/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── logger.py
│   ├── fetch.py
│   ├── normalize.py
│   ├── metadata.py
│   ├── markdown_writer.py
│   ├── chunker.py
│   ├── embedder.py
│   └── pipeline.py
├── main.py
├── requirements.txt
└── README.md
```

### Adding Custom Embedding Providers

Edit `src/embedder.py` to add support for other providers (Anthropic, Cohere, etc.).

## License

MIT

## Contributing

Contributions welcome! Please open an issue or submit a PR.
