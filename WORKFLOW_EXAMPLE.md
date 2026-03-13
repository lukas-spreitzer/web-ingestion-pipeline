# Complete Workflow Example

This guide shows a complete workflow for ingesting an entire website into your vector database.

## Workflow

```
1. Discover URLs → 2. Review & Filter → 3. Ingest → 4. Query
```

## Step-by-Step Example

### Step 1: Discover All URLs

Find all pages on the website:

```bash
python discover_urls.py https://westbahn.at --max-depth 2 --output westbahn_urls.txt
```

**Output:**
```
============================================================
URL DISCOVERY SUMMARY
============================================================
URLs Discovered:  127
URLs Visited:     45
Duration:         45.32 seconds
Output File:      westbahn_urls.txt
============================================================
```

### Step 2: Review & Filter (Optional)

Check what was discovered:

```bash
cat westbahn_urls.txt
```

Filter to specific sections:

```bash
# Only FAQ pages
grep "faq" westbahn_urls.txt > faq_urls.txt

# Only German pages (exclude /en/)
grep -v "/en/" westbahn_urls.txt > de_only_urls.txt

# Exclude admin/login pages
grep -v "admin\|login\|auth" westbahn_urls.txt > public_urls.txt
```

### Step 3: Ingest All Pages

Process all discovered URLs:

```bash
python main.py --file westbahn_urls.txt
```

**Output:**
```
============================================================
PIPELINE SUMMARY
============================================================
✓ 127 URLs successfully processed
✗ 0 URLs failed
⊘ 12 URLs skipped (duplicates)
Total chunks created: 456
============================================================
```

### Step 4: Query the Data

Use the example query script:

```bash
python examples/query_qdrant.py
```

Or query programmatically:

```python
from qdrant_client import QdrantClient

client = QdrantClient(host="localhost", port=6333)

results = client.search(
    collection_name="web_pages",
    query_text="Fahrgastrechte Verspätung",
    limit=5
)

for result in results:
    print(f"Score: {result.score}")
    print(f"URL: {result.payload['url']}")
    print(f"Title: {result.payload['title']}")
    print(f"Content: {result.payload['text'][:200]}...")
    print("-" * 60)
```

## Common Workflows

### Workflow A: Entire Website

**Use case:** Ingest everything

```bash
# 1. Discover (deep)
python discover_urls.py https://example.com --max-depth 3

# 2. Ingest all
python main.py --file discovered_urls.txt
```

### Workflow B: Specific Section

**Use case:** Only documentation or blog

```bash
# 1. Discover from section
python discover_urls.py https://example.com/docs --max-depth 2

# 2. Ingest
python main.py --file discovered_urls.txt
```

### Workflow C: Multiple Sections

**Use case:** Docs + Blog, but not marketing pages

```bash
# 1. Discover docs
python discover_urls.py https://example.com/docs --max-depth 2 --output docs_urls.txt

# 2. Discover blog
python discover_urls.py https://example.com/blog --max-depth 2 --output blog_urls.txt

# 3. Combine
cat docs_urls.txt blog_urls.txt > combined_urls.txt

# 4. Remove duplicates and ingest
sort -u combined_urls.txt | python main.py --file -
```

### Workflow D: Incremental Updates

**Use case:** Update with new content periodically

```bash
# First run
python discover_urls.py https://example.com --output urls_2024_12_08.txt
python main.py --file urls_2024_12_08.txt

# Later update (new URLs only)
python discover_urls.py https://example.com --output urls_2024_12_15.txt

# Find new URLs
comm -13 <(sort urls_2024_12_08.txt) <(sort urls_2024_12_15.txt) > new_urls.txt

# Ingest only new content
python main.py --file new_urls.txt
```

### Workflow E: Multi-Language Site

**Use case:** Separate German and English content

```bash
# 1. Discover all
python discover_urls.py https://example.com --max-depth 2

# 2. Split by language
grep "/de/" discovered_urls.txt > de_urls.txt
grep "/en/" discovered_urls.txt > en_urls.txt

# 3. Ingest separately (optional: different collections)
python main.py --file de_urls.txt
python main.py --file en_urls.txt
```

## Advanced Filtering

### Filter by Pattern

```bash
# Only product pages
grep "/products/" discovered_urls.txt > product_urls.txt

# Exclude pagination
grep -v "page=" discovered_urls.txt > no_pagination_urls.txt

# Only specific file types
grep "\.html$\|/$" discovered_urls.txt > html_only_urls.txt
```

### Filter by HTTP Status

```bash
# Check which URLs are accessible
while read url; do
  status=$(curl -s -o /dev/null -w "%{http_code}" "$url")
  if [ "$status" = "200" ]; then
    echo "$url"
  fi
done < discovered_urls.txt > valid_urls.txt
```

### Manual Review in Editor

```bash
# Edit in your favorite editor
code discovered_urls.txt  # VS Code
vim discovered_urls.txt   # Vim
nano discovered_urls.txt  # Nano

# Remove unwanted lines, then save
python main.py --file discovered_urls.txt
```

## Monitoring Progress

### Real-time Progress

```bash
# Watch logs in real-time
tail -f logs/pipeline.log
```

### Count Progress

```bash
# Count processed files
ls -1 data/processed/*.md | wc -l

# Count chunks
ls -1 data/chunks/*.md | wc -l
```

### Check Qdrant

```bash
# Open Qdrant dashboard
open http://localhost:6333/dashboard
```

## Troubleshooting Workflows

### Issue: Too Many URLs

**Problem:** Discovered 10,000+ URLs

**Solution:**
```bash
# Sample URLs (every 10th)
awk 'NR % 10 == 0' discovered_urls.txt > sampled_urls.txt
python main.py --file sampled_urls.txt
```

### Issue: Some URLs Fail

**Problem:** Pipeline fails on certain URLs

**Solution:**
```bash
# Process one by one and log failures
while read url; do
  echo "Processing: $url"
  python main.py "$url" || echo "$url" >> failed_urls.txt
done < discovered_urls.txt
```

### Issue: Out of Memory

**Problem:** Running out of RAM

**Solution:**
```bash
# Process in batches
split -l 100 discovered_urls.txt batch_

for file in batch_*; do
  echo "Processing batch: $file"
  python main.py --file "$file"
  sleep 10  # Cool-down between batches
done
```

## Performance Tips

### Parallel Discovery (Multiple Sites)

```bash
# Run discoveries in parallel
python discover_urls.py https://site1.com --output site1.txt &
python discover_urls.py https://site2.com --output site2.txt &
python discover_urls.py https://site3.com --output site3.txt &
wait

# Ingest all
cat site1.txt site2.txt site3.txt > all_urls.txt
python main.py --file all_urls.txt
```

### Sequential Processing

For best stability, process sequentially:

```bash
# Discovery
python discover_urls.py https://example.com

# Review
less discovered_urls.txt

# Ingest
python main.py --file discovered_urls.txt
```

## Summary

**Basic workflow:**
1. ✅ Discover URLs: `python discover_urls.py <url>`
2. ✅ Review results: `cat discovered_urls.txt`
3. ✅ Ingest: `python main.py --file discovered_urls.txt`
4. ✅ Query: Use Qdrant dashboard or Python client

**Advanced:**
- Filter URLs with grep/awk/sed
- Process in batches for large sites
- Incremental updates for content changes
- Multi-language handling
