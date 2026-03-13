# URL Discovery Tool

A powerful tool to discover all URLs on a website by recursively following internal links.

## Quick Start

```bash
# Discover URLs on a website
python discover_urls.py https://example.com

# Specify max depth
python discover_urls.py https://example.com --max-depth 3

# Save to specific file
python discover_urls.py https://example.com --output my_urls.txt
```

## Features

✅ **Recursive crawling** - Follows internal links to discover all pages
✅ **Depth control** - Limit how deep to crawl
✅ **Same-domain filtering** - Only discovers URLs from the same domain
✅ **Deduplication** - Automatically removes duplicate URLs
✅ **Progress tracking** - Shows real-time progress with statistics
✅ **Resume support** - Can be interrupted (Ctrl+C) and saves partial results
✅ **Fast** - Uses async crawling for speed
✅ **Smart normalization** - Handles relative URLs, removes fragments

## Usage

### Basic Usage

```bash
python discover_urls.py https://westbahn.at
```

This will:
- Start from `https://westbahn.at`
- Crawl up to depth 2 (default)
- Save results to `discovered_urls.txt` (default)

### Advanced Options

```bash
python discover_urls.py https://westbahn.at \
  --max-depth 3 \
  --output westbahn_urls.txt
```

**Options:**
- `--max-depth, -d` - Maximum depth to crawl (default: 2)
  - Depth 0 = only start URL
  - Depth 1 = start URL + direct links
  - Depth 2 = start URL + direct links + their links
  - etc.
- `--output, -o` - Output file name (default: discovered_urls.txt)

### Examples

**Shallow crawl (fast):**
```bash
python discover_urls.py https://docs.example.com --max-depth 1
```

**Deep crawl (comprehensive):**
```bash
python discover_urls.py https://blog.example.com --max-depth 4
```

**Multiple domains:**
```bash
# Each domain needs its own run
python discover_urls.py https://westbahn.at --output westbahn_urls.txt
python discover_urls.py https://example.com --output example_urls.txt
```

## Output

### Output File

The script creates a text file with one URL per line, sorted alphabetically:

```
https://westbahn.at
https://westbahn.at/agb
https://westbahn.at/fahrplan
https://westbahn.at/fragen-antworten
https://westbahn.at/fragen-antworten/faq/fahrgastrechte
https://westbahn.at/kontakt
https://westbahn.at/ticket
```

### Summary Statistics

After completion, you'll see a summary:

```
============================================================
URL DISCOVERY SUMMARY
============================================================
Start URL:        https://westbahn.at
Domain:           westbahn.at
Max Depth:        2
Duration:         45.32 seconds

URLs Discovered:  127
URLs Visited:     45
URLs Failed:      2

URLs by Depth:
  Depth 0:       1 URLs
  Depth 1:       15 URLs
  Depth 2:       29 URLs

Output File:      discovered_urls.txt
============================================================
```

**Explanation:**
- **URLs Discovered** - Total unique URLs found (including queued)
- **URLs Visited** - URLs actually crawled
- **URLs Failed** - URLs that couldn't be fetched
- **URLs by Depth** - Distribution across depth levels

## Using with the Pipeline

Once you've discovered URLs, feed them to the ingestion pipeline:

```bash
# 1. Discover URLs
python discover_urls.py https://westbahn.at --output westbahn_urls.txt

# 2. Ingest all discovered URLs
python main.py --file westbahn_urls.txt
```

This two-step process lets you:
1. **Review** the URLs before ingesting
2. **Filter** unwanted URLs (edit the file)
3. **Track** which URLs you've already discovered

## How It Works

### 1. URL Normalization

The tool normalizes URLs to avoid duplicates:
- Removes fragments (`#section`)
- Adds scheme if missing (`/page` → `https://example.com/page`)
- Removes trailing slashes (except root)
- Resolves relative URLs

### 2. Breadth-First Search (BFS)

Uses BFS to explore URLs level by level:

```
Depth 0: https://example.com
         ↓
Depth 1: /about, /contact, /blog
         ↓
Depth 2: /blog/post-1, /blog/post-2, /about/team
```

### 3. Same-Domain Filtering

Only follows links to the same domain:
- ✅ `https://westbahn.at/fahrplan` (same domain)
- ✅ `https://westbahn.at/en/schedule` (same domain)
- ❌ `https://facebook.com` (different domain)
- ❌ `https://booking.westbahn.com` (different subdomain)

### 4. Link Extraction

Uses Crawl4AI to extract links from each page:
- Parses HTML to find `<a>` tags
- Extracts `href` attributes
- Filters to internal links only
- Handles JavaScript-loaded links

## Performance

**Speed:**
- ~2-3 seconds per page (depends on page complexity)
- Async crawling for efficiency
- Parallel link extraction

**Resources:**
- Memory: ~100-200MB per crawl
- Network: Depends on site size and depth

**Example timings:**
- Small site (20 pages, depth 2): ~1 minute
- Medium site (100 pages, depth 2): ~5 minutes
- Large site (500 pages, depth 3): ~30 minutes

## Tips & Best Practices

### 1. Start Shallow

Test with depth 1 first to see how many pages exist:

```bash
python discover_urls.py https://example.com --max-depth 1
```

Then increase if needed.

### 2. Filter After Discovery

Edit the output file to remove unwanted URLs:

```bash
# Remove URLs containing "admin" or "login"
grep -v "admin\|login" discovered_urls.txt > filtered_urls.txt
```

### 3. Handle Large Sites

For very large sites, consider:
- Lower max-depth
- Multiple runs on specific sections
- Filtering by URL patterns

```bash
# Crawl docs section only
python discover_urls.py https://example.com/docs --max-depth 3
```

### 4. Rate Limiting

The tool respects the site by:
- Using reasonable timeouts (30s per page)
- Processing one page at a time
- Following robots.txt (future enhancement)

### 5. Resume Interrupted Crawls

If interrupted (Ctrl+C), the script saves discovered URLs:

```bash
python discover_urls.py https://example.com
# Press Ctrl+C after a while
# Output file contains all URLs discovered so far
```

## Troubleshooting

### "Failed to crawl" errors

**Symptom:** Some URLs show as failed

**Solutions:**
- Check if the site is accessible
- Try with lower max-depth
- Check site's robots.txt
- Some pages may require authentication

### Too many URLs discovered

**Symptom:** Discovering thousands of URLs

**Solutions:**
- Lower max-depth: `--max-depth 1`
- Filter output file after discovery
- Start from a more specific URL

### Too slow

**Symptom:** Taking too long to complete

**Solutions:**
- Lower max-depth
- Crawl specific sections separately
- Check page_timeout in code (default: 30s)

### Missing URLs

**Symptom:** Expected URLs not found

**Reasons:**
- Behind authentication
- Loaded via JavaScript (requires interaction)
- Different subdomain
- Linked from external sites only
- Max depth not reached

## Integration Examples

### Combine with grep

```bash
# Find all FAQ pages
python discover_urls.py https://westbahn.at
grep -i "faq\|frage" discovered_urls.txt > faq_urls.txt
python main.py --file faq_urls.txt
```

### Combine with find/replace

```bash
# Convert to different language
python discover_urls.py https://example.com/en
sed 's|/en/|/de/|g' discovered_urls.txt > german_urls.txt
```

### Combine with curl for testing

```bash
# Test each URL
while read url; do
  echo "Testing: $url"
  curl -I "$url" | head -1
done < discovered_urls.txt
```

## Future Enhancements

Potential future features:
- [ ] Respect robots.txt
- [ ] Sitemap.xml parsing
- [ ] Rate limiting configuration
- [ ] Parallel crawling (multiple pages at once)
- [ ] Resume from saved state
- [ ] URL pattern filtering
- [ ] Export to CSV/JSON
- [ ] Subdomain discovery option

## Comparison with Other Tools

| Feature | discover_urls.py | wget -r | sitemap.xml |
|---------|-----------------|---------|-------------|
| Depth control | ✅ | ✅ | ❌ |
| JS rendering | ✅ | ❌ | ❌ |
| Same-domain only | ✅ | ❌ | ✅ |
| Summary stats | ✅ | ❌ | ❌ |
| URL only (no download) | ✅ | ❌ | ✅ |
| Real-time progress | ✅ | ❌ | N/A |

## Credits

Built with:
- [Crawl4AI](https://github.com/unclecode/crawl4ai) - Web crawling
- [Playwright](https://playwright.dev/) - Browser automation
- Python asyncio - Async processing
