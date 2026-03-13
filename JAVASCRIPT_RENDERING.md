# JavaScript Rendering & Dynamic Content Support

This document explains how the web-ingestion-pipeline handles JavaScript-loaded content, including CMS content, lazy loading, infinite scroll, and other dynamic page elements.

## Overview

The pipeline uses [Crawl4AI](https://github.com/unclecode/crawl4ai) with full browser automation support to handle modern web pages that load content dynamically via JavaScript. This ensures that content from content management systems (CMS), WYSIWYG editors, and single-page applications (SPAs) is properly captured.

## Features

### 1. Full JavaScript Rendering
- Executes JavaScript on the page before extracting content
- Waits for dynamic content to load
- Supports multiple wait conditions (DOM ready, network idle, custom selectors)

### 2. Infinite Scroll & Lazy Loading
- Automatically scrolls through pages to trigger lazy-loaded content
- Configurable scroll behavior (distance, delay, max attempts)
- Handles images and content that load on scroll

### 3. Browser Control
- Configurable browser type (Chromium, Firefox, WebKit)
- Headless or headed mode
- Custom viewport sizes for responsive content
- Persistent browser sessions for authenticated sites

### 4. Custom JavaScript Execution
- Execute custom JavaScript code on pages
- Click buttons, expand sections, trigger events
- Full control over page interactions

### 5. Screenshot Capture
- Capture screenshots for debugging
- Visual verification of what content was loaded
- Stored alongside raw HTML

## Configuration

All settings are configured in `config/config.yaml`:

### Basic JavaScript Settings

```yaml
# JavaScript rendering configuration
js_enabled: true  # Enable JavaScript rendering
js_wait_for: networkidle  # Wait strategy (see below)
js_timeout: 60000  # Max wait time (60 seconds)
delay_before_return: 3000  # Extra delay after page load (3 seconds)
```

**Wait strategies (`js_wait_for`):**
- `networkidle` - Best for dynamic content (waits for all network activity to settle)
- `domcontentloaded` - Balanced option (waits for DOM to be ready)
- `load` - Fastest option (waits for initial page load, may miss late-loading content)
- CSS selector (e.g., `#content-loaded`) - Wait for a specific element to appear

**Important:** The standard wait strategies (networkidle, domcontentloaded, load) work through the combination of `js_timeout` and `delay_before_return`. The crawler waits up to `js_timeout` for the page to load, then waits an additional `delay_before_return` milliseconds for any late-loading content.

**Tip:** If content is still missing, increase `delay_before_return` (try 5000ms or 10000ms for very slow sites).

### Browser Configuration

```yaml
# Browser configuration
headless: true  # Run browser without GUI
browser_type: chromium  # chromium, firefox, or webkit
viewport_width: 1920  # Browser window width
viewport_height: 1080  # Browser window height
user_data_dir: null  # Path to persistent profile (null = temporary)
accept_downloads: false  # Allow file downloads
ignore_https_errors: false  # Ignore SSL certificate errors
```

### Infinite Scroll & Lazy Loading

```yaml
# Lazy loading & infinite scroll support
simulate_user: true  # Enable automatic scrolling
scroll_delay: 0.5  # Delay between scrolls (seconds)
scroll_distance: 500  # Pixels to scroll per step
max_scroll_attempts: 10  # Stop after this many attempts with no new content
```

**How it works:**
1. Page scrolls down by `scroll_distance` pixels
2. Waits `scroll_delay` seconds for content to load
3. Checks if page height increased (new content loaded)
4. Repeats up to `max_scroll_attempts` times without new content
5. Scrolls back to top when done

### Screenshot Debugging

```yaml
# Screenshots for debugging
take_screenshot: false  # Enable screenshot capture
screenshot_dir: ./data/screenshots  # Where to save screenshots
```

Enable this to capture what the browser actually sees. Useful for debugging dynamic content issues.

### Custom JavaScript Execution

```yaml
# Custom JavaScript execution
custom_js_code: |
  // Example: Click "Load More" button
  const loadMoreBtn = document.querySelector('.load-more-button');
  if (loadMoreBtn) {
    loadMoreBtn.click();
    await new Promise(resolve => setTimeout(resolve, 2000));
  }
```

## Usage Examples

### Example 1: CMS with Lazy Loading Images

Many CMS platforms (WordPress, Drupal, Contentful) use lazy loading for images:

```yaml
js_enabled: true
js_wait_for: networkidle
delay_before_return: 3000  # 3 seconds - increase if content still missing
simulate_user: true
scroll_delay: 0.5
scroll_distance: 500
max_scroll_attempts: 10
```

Then run:
```bash
python main.py https://example-cms-site.com/article
```

### Example 2: Infinite Scroll Blog

For blogs with infinite scroll (Medium, Dev.to, etc.):

```yaml
js_enabled: true
js_wait_for: networkidle
delay_before_return: 3000  # Longer delay for slow connections
simulate_user: true
scroll_delay: 1.0  # Slower scrolling
scroll_distance: 800  # Larger scroll distance
max_scroll_attempts: 20  # More attempts to get all content
```

### Example 3: SPA with Custom Load Button

For single-page apps with "Load More" buttons:

```yaml
js_enabled: true
js_wait_for: domcontentloaded
delay_before_return: 1000
custom_js_code: |
  (async () => {
    // Click load more button multiple times
    for (let i = 0; i < 5; i++) {
      const btn = document.querySelector('.load-more, .show-more, [data-load-more]');
      if (btn && btn.offsetParent !== null) {
        btn.click();
        await new Promise(resolve => setTimeout(resolve, 2000));
      } else {
        break;
      }
    }
  })();
```

### Example 4: Protected Content (Login Required)

For sites requiring authentication:

1. First, create a persistent browser profile:
```yaml
headless: false  # See the browser
user_data_dir: ./browser_profile  # Persistent profile
```

2. Run once and manually log in:
```bash
python main.py https://protected-site.com
```

3. Log in manually in the browser window
4. Next runs will reuse the authenticated session:
```yaml
headless: true  # Can now run headless
user_data_dir: ./browser_profile  # Same profile
```

### Example 5: Debugging Dynamic Content

When content isn't loading properly:

```yaml
js_enabled: true
js_wait_for: networkidle
delay_before_return: 5000  # Very long delay
take_screenshot: true  # Capture what browser sees
headless: false  # Watch browser in action
simulate_user: true
```

Check `data/screenshots/` to see what the browser actually loaded.

## Common Patterns

### Content Management Systems (CMS)

Most CMS platforms load content dynamically:

**WordPress, Drupal, Joomla:**
```yaml
js_wait_for: networkidle
delay_before_return: 2000
simulate_user: true
```

**Contentful, Strapi, Sanity:**
```yaml
js_wait_for: networkidle
delay_before_return: 3000  # Headless CMS can be slower
```

**Webflow, Wix, Squarespace:**
```yaml
js_wait_for: networkidle
delay_before_return: 2000
simulate_user: true  # Often use lazy loading
```

### E-commerce Sites

Product listings and lazy-loaded images:

```yaml
js_wait_for: networkidle
delay_before_return: 2000
simulate_user: true
scroll_delay: 0.8
max_scroll_attempts: 15
```

### News & Media Sites

Articles with ads and embedded content:

```yaml
js_wait_for: networkidle
delay_before_return: 3000  # Wait for ads to load
simulate_user: true
ignore_https_errors: false  # Some ads use HTTPS
```

### Documentation Sites

API docs and technical documentation:

```yaml
js_wait_for: domcontentloaded  # Usually static once loaded
delay_before_return: 1000
deep_crawl: true  # Crawl multiple pages
max_crawl_depth: 3
```

## Troubleshooting

### Content Not Loading

**Symptom:** Missing content that appears in browser

**Solutions:**
1. Increase `delay_before_return` (try 5000ms)
2. Change `js_wait_for` to `networkidle`
3. Enable screenshots to see what's loading
4. Add custom JavaScript to trigger loading

### Timeout Errors

**Symptom:** "Page timeout exceeded" errors

**Solutions:**
1. Increase `js_timeout` (try 90000ms)
2. Change `js_wait_for` from `networkidle` to `domcontentloaded`
3. Check if site is blocking automated access

### Infinite Scroll Not Working

**Symptom:** Only first page of content captured

**Solutions:**
1. Increase `max_scroll_attempts`
2. Increase `scroll_delay` (slow connections need more time)
3. Try larger `scroll_distance`
4. Use custom JavaScript to click "Load More" buttons

### Memory Issues

**Symptom:** Browser crashes or system slowdown

**Solutions:**
1. Reduce `max_scroll_attempts`
2. Process URLs one at a time instead of batches
3. Reduce `viewport_width` and `viewport_height`
4. Enable `headless: true`

### Authentication Not Persisting

**Symptom:** Need to log in every time

**Solutions:**
1. Set `user_data_dir` to persistent path
2. Run first crawl with `headless: false` and log in manually
3. Ensure the directory persists between runs
4. Some sites may require cookies to be set differently

## Performance Considerations

### Speed vs. Completeness Trade-offs

**Faster (may miss content):**
```yaml
js_wait_for: domcontentloaded
delay_before_return: 500
simulate_user: false
```

**Balanced (recommended):**
```yaml
js_wait_for: networkidle
delay_before_return: 2000
simulate_user: true
scroll_delay: 0.5
max_scroll_attempts: 10
```

**Maximum completeness (slower):**
```yaml
js_wait_for: networkidle
delay_before_return: 5000
simulate_user: true
scroll_delay: 1.0
max_scroll_attempts: 20
```

### Resource Usage

- **Headless mode** uses less memory than headed
- **Scrolling** increases page load time proportionally
- **Screenshots** consume disk space (~100KB-2MB per page)
- **Deep crawling** multiplies resource usage by number of pages

## Advanced: Custom JavaScript Hooks

You can execute complex JavaScript operations:

### Example: Handle Shadow DOM
```javascript
// Access shadow DOM content
const shadowHost = document.querySelector('#shadow-host');
if (shadowHost && shadowHost.shadowRoot) {
  const content = shadowHost.shadowRoot.querySelector('.content');
  // Expose shadow DOM content to main document
  shadowHost.dataset.shadowContent = content.innerText;
}
```

### Example: Wait for AJAX Requests
```javascript
// Wait for all pending AJAX requests
await new Promise((resolve) => {
  const checkAjax = () => {
    if (window.jQuery && jQuery.active === 0) {
      resolve();
    } else if (!window.jQuery) {
      resolve();  // No jQuery, assume no AJAX
    } else {
      setTimeout(checkAjax, 100);
    }
  };
  checkAjax();
});
```

### Example: Extract JSON-LD Data
```javascript
// Extract structured data
const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
const structuredData = Array.from(jsonLdScripts).map(script => {
  try {
    return JSON.parse(script.textContent);
  } catch (e) {
    return null;
  }
}).filter(data => data !== null);

// Store in DOM for extraction
document.body.dataset.structuredData = JSON.stringify(structuredData);
```

## Best Practices

1. **Start conservative:** Begin with defaults, adjust only if content is missing
2. **Use screenshots:** Enable screenshots for debugging, disable for production
3. **Monitor logs:** Check `logs/pipeline.log` for JavaScript errors and warnings
4. **Test incrementally:** Test settings on one page before batch processing
5. **Respect robots.txt:** Check site's crawling policies
6. **Rate limit:** Add delays between requests to avoid overloading servers
7. **Cache when possible:** Consider enabling cache for static content

## Technical Details

### How It Works

1. **Browser Launch:** Playwright launches configured browser (Chromium/Firefox/WebKit)
2. **Page Navigation:** Browser navigates to target URL
3. **JavaScript Execution:** All JavaScript on page executes naturally
4. **Custom JS:** Optional custom JavaScript code runs
5. **Scrolling:** If enabled, simulates user scrolling to trigger lazy loading
6. **Wait Condition:** Waits for specified condition (networkidle/DOM ready/selector)
7. **Additional Delay:** Waits extra time specified in `delay_before_return`
8. **Content Extraction:** Captures fully-rendered HTML
9. **Screenshot:** Optionally captures page screenshot
10. **Storage:** Saves HTML and screenshot to disk

### Under the Hood

The fetch module uses three main Crawl4AI components:

- **BrowserConfig:** Controls browser settings, viewport, authentication
- **CrawlerRunConfig:** Controls page loading, JavaScript, timeouts
- **AsyncWebCrawler:** Manages browser lifecycle and page crawling

JavaScript code is injected using Playwright's `page.evaluate()` which runs in the page context with full access to the DOM and JavaScript environment.

## References

- [Crawl4AI Documentation](https://docs.crawl4ai.com/)
- [Playwright Documentation](https://playwright.dev/)
- [Web Scraping Best Practices](https://developers.google.com/search/docs/advanced/guidelines/webmaster-guidelines)

## Support

For issues related to:
- **Configuration:** Check this guide and `config/config.yaml` comments
- **JavaScript errors:** Enable screenshots and check logs
- **Site-specific issues:** Try custom JavaScript or wait conditions
- **Performance:** See Performance Considerations section above

For bugs or feature requests, open an issue on GitHub.
