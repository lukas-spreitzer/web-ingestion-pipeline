# Project Structure

Complete overview of the web ingestion pipeline codebase.

## Directory Structure

```
web-ingestion-pipeline/
├── config/
│   └── config.yaml              # Pipeline configuration
├── src/                         # Source code modules
│   ├── __init__.py
│   ├── config_loader.py         # Configuration loader
│   ├── logger.py                # Logging utility
│   ├── fetch.py                 # Web scraping with Crawl4AI
│   ├── normalize.py             # HTML to Markdown conversion
│   ├── metadata.py              # Metadata extraction
│   ├── markdown_writer.py       # Markdown file writer
│   ├── chunker.py               # Text chunking
│   ├── embedder.py              # Embedding generation & Qdrant insertion
│   └── pipeline.py              # Main pipeline orchestrator
├── data/                        # Generated data (gitignored)
│   ├── raw/                     # Raw HTML files
│   ├── processed/               # Processed Markdown files
│   └── chunks/                  # Chunked Markdown files
├── logs/                        # Log files (gitignored)
│   └── pipeline.log
├── examples/                    # Example files and scripts
│   ├── example_processed.md     # Example processed Markdown
│   ├── example_chunk_0.md       # Example chunk file
│   ├── example_chunk_1.md
│   ├── sample_urls.txt          # Sample URLs for testing
│   └── query_qdrant.py          # Example query script
├── qdrant_storage/              # Qdrant data directory (gitignored)
├── main.py                      # Main entry point
├── test_setup.py                # Setup verification script
├── docker-compose.yml           # Docker Compose for Qdrant
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── .gitignore
├── README.md                    # Main documentation
├── QUICKSTART.md                # Quick start guide
└── PROJECT_STRUCTURE.md         # This file
```

## Module Descriptions

### config_loader.py

Singleton configuration loader that:
- Loads settings from `config/config.yaml`
- Creates required directories
- Provides global config access

**Key Classes:**
- `Config`: Singleton configuration manager

**Usage:**
```python
from src.config_loader import config
config.load()
chunk_size = config.get('chunk_size', 1000)
```

### logger.py

Centralized logging utility that:
- Logs to both console and file
- Formats log messages consistently
- Provides global logger instance

**Key Functions:**
- `setup_logger()`: Creates configured logger
- `get_logger()`: Returns global logger instance

**Usage:**
```python
from src.logger import get_logger
logger = get_logger()
logger.info("Processing started")
```

### fetch.py

Web scraping module using Crawl4AI that:
- Fetches web pages asynchronously
- Saves raw HTML to disk
- Generates unique UUIDs for pages

**Key Functions:**
- `fetch_html(url)`: Scrapes a URL and returns HTML, filepath, and UUID

**Usage:**
```python
from src.fetch import fetch_html
html, filepath, page_id = fetch_html("https://example.com")
```

### normalize.py

HTML to Markdown conversion that:
- Extracts main content using readability
- Removes ads, navbars, cookie banners
- Converts clean HTML to Markdown
- Preserves headings, lists, and tables

**Key Functions:**
- `normalize_html_to_markdown(html)`: Converts HTML to clean Markdown

**Usage:**
```python
from src.normalize import normalize_html_to_markdown
markdown = normalize_html_to_markdown(html_string)
```

### metadata.py

Metadata extraction that:
- Extracts page title from `<title>` or `<h1>`
- Computes SHA1 hash of raw HTML
- Generates timestamps
- Prepares metadata dictionary

**Key Functions:**
- `extract_metadata(html, url, page_id, version)`: Extracts all metadata

**Usage:**
```python
from src.metadata import extract_metadata
metadata = extract_metadata(html, url, page_id)
```

### markdown_writer.py

Markdown file writer that:
- Creates YAML front matter with metadata
- Writes Markdown to `data/processed/`
- Returns filepath

**Key Functions:**
- `write_markdown_file(metadata, markdown_body)`: Writes Markdown with front matter

**Usage:**
```python
from src.markdown_writer import write_markdown_file
filepath = write_markdown_file(metadata, markdown_content)
```

### chunker.py

Text chunking module that:
- Splits Markdown by natural boundaries (paragraphs)
- Maintains ~1,000 character chunks
- Adds overlap between chunks
- Saves chunks with metadata to `data/chunks/`

**Key Functions:**
- `chunk_markdown(file_path)`: Chunks a Markdown file

**Usage:**
```python
from src.chunker import chunk_markdown
chunks = chunk_markdown("/path/to/file.md")
```

### embedder.py

Embedding and vector database module that:
- Generates embeddings using OpenAI
- Manages Qdrant collection
- Inserts vectors with metadata
- Handles batch operations

**Key Classes:**
- `Embedder`: Embedding generator and Qdrant manager

**Key Functions:**
- `embed_and_insert(chunks)`: Embeds chunks and inserts to Qdrant

**Usage:**
```python
from src.embedder import embed_and_insert
embed_and_insert(chunks)
```

### pipeline.py

Main orchestrator that:
- Coordinates all pipeline steps
- Handles deduplication via SHA1
- Processes multiple URLs
- Provides progress tracking

**Key Classes:**
- `Pipeline`: Main pipeline orchestrator

**Key Functions:**
- `run_pipeline(url_list)`: Processes a list of URLs

**Usage:**
```python
from src.pipeline import run_pipeline
results = run_pipeline(["https://example.com"])
```

## Entry Points

### main.py

Command-line interface that:
- Accepts URLs via arguments or file
- Loads configuration
- Runs the pipeline
- Displays summary

**Usage:**
```bash
python main.py https://example.com
python main.py --file urls.txt
python main.py --config custom.yaml https://example.com
```

### test_setup.py

Verification script that tests:
- Python package imports
- Environment variables
- Qdrant connection
- Configuration loading
- Directory structure

**Usage:**
```bash
python test_setup.py
```

## Configuration Files

### config/config.yaml

Main configuration with:
- Directory paths
- Qdrant connection settings
- Embedding configuration
- Chunking parameters
- Logging settings

### .env

Environment variables:
- `OPENAI_API_KEY`: OpenAI API key for embeddings

### docker-compose.yml

Docker Compose configuration for Qdrant:
- Port mappings (6333, 6334)
- Volume mounts for persistence
- Restart policy

## Data Flow

1. **Input**: URL(s) provided via CLI
2. **Fetch**: Crawl4AI scrapes page → saves raw HTML
3. **Normalize**: HTML → clean Markdown
4. **Metadata**: Extract title, compute SHA1 hash
5. **Dedup Check**: Skip if hash exists in Qdrant
6. **Write**: Save Markdown with YAML front matter
7. **Chunk**: Split into ~1K character chunks
8. **Embed**: Generate OpenAI embeddings
9. **Insert**: Store vectors + metadata in Qdrant
10. **Output**: Logs and file artifacts

## Key Design Decisions

### Modularity
Each step is a separate module for easy testing and modification.

### Deduplication
SHA1 hashing prevents reprocessing identical pages.

### File Output
All intermediate artifacts saved for debugging and transparency.

### Async Operations
Crawl4AI uses async for efficient scraping.

### Vector Storage
Qdrant provides scalable similarity search.

### Overlap Chunking
Chunks overlap to preserve context across boundaries.

## Extension Points

### Custom Embedding Providers
Modify `src/embedder.py` to add Anthropic, Cohere, etc.

### Different Vector DBs
Replace Qdrant client in `src/embedder.py` with Pinecone, Weaviate, etc.

### Custom Chunking
Modify `src/chunker.py` for semantic or fixed-size chunking.

### Additional Metadata
Extend `src/metadata.py` to extract author, date, keywords, etc.

### Batch Processing
Modify `src/pipeline.py` to process URLs in parallel.

## Testing Strategy

Run tests in this order:
1. `python test_setup.py` - Verify setup
2. `python main.py https://example.com` - Test single URL
3. `python main.py --file examples/sample_urls.txt` - Test batch
4. `python examples/query_qdrant.py` - Test queries

## Production Considerations

For production deployment:
- Use managed Qdrant (cloud.qdrant.io)
- Add rate limiting for API calls
- Implement retry logic for failed pages
- Add monitoring and alerting
- Use celery/RQ for distributed processing
- Add authentication for Qdrant
- Implement incremental updates (check for page changes)
- Add error recovery and checkpointing

## License

MIT
