"""
Simple and reliable web page fetching using Crawl4AI.
Based on official Crawl4AI examples and best practices.
"""
import asyncio
import uuid
from pathlib import Path
from typing import List, Dict
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from .config_loader import config
from .logger import get_logger


async def fetch_html_async(url: str, deep_crawl: bool = False, max_depth: int = 2) -> List[Dict[str, str]]:
    """
    Fetch HTML from a URL with JavaScript rendering support.

    Simple, reliable implementation that handles:
    - JavaScript-loaded content
    - Lazy-loaded images
    - Dynamic content
    - CMS platforms

    Args:
        url: URL to fetch
        deep_crawl: If True, crawl the entire site following links (not yet implemented)
        max_depth: Maximum depth to crawl (only used if deep_crawl=True)

    Returns:
        List of dicts with keys: 'html', 'filepath', 'page_id', 'url', 'screenshot_path'
    """
    logger = get_logger()
    logger.info(f"Fetching URL: {url}")

    try:
        # Get configuration
        headless = config.get('headless', True)
        viewport_width = config.get('viewport_width', 1920)
        viewport_height = config.get('viewport_height', 1080)
        page_timeout = config.get('js_timeout', 60000)
        take_screenshot = config.get('take_screenshot', False)

        logger.info(f"Config: headless={headless}, viewport={viewport_width}x{viewport_height}, timeout={page_timeout}ms")

        # Configure browser - simple and reliable
        browser_config = BrowserConfig(
            headless=headless,
            viewport_width=viewport_width,
            viewport_height=viewport_height,
            verbose=True
        )

        # Configure crawler - based on official examples
        crawler_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,  # Always fetch fresh
            page_timeout=page_timeout,     # How long to wait for page load
            wait_for_images=True,          # Wait for images to load
            remove_overlay_elements=True,  # Remove popups, cookie banners, etc.
            screenshot=take_screenshot     # Capture screenshot if enabled
        )

        # Prepare directories
        base_dir = Path(__file__).parent.parent
        raw_dir = base_dir / config.get('raw_dir', './data/raw')
        raw_dir.mkdir(parents=True, exist_ok=True)

        screenshot_dir = None
        if take_screenshot:
            screenshot_dir = base_dir / config.get('screenshot_dir', './data/screenshots')
            screenshot_dir.mkdir(parents=True, exist_ok=True)

        results = []

        # Crawl the page
        async with AsyncWebCrawler(config=browser_config) as crawler:
            logger.info(f"Starting crawl of {url}...")

            try:
                result = await crawler.arun(url=url, config=crawler_config)
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Crawl failed: {error_msg}", exc_info=True)
                raise Exception(f"Failed to fetch {url}: {error_msg}")

            if not result.success:
                logger.error(f"Failed to fetch {url}: {result.error_message}")
                raise Exception(f"Failed to fetch {url}: {result.error_message}")

            # Generate UUID for this page
            page_id = str(uuid.uuid4())

            # Save raw HTML
            raw_filename = f"{page_id}.html"
            raw_filepath = raw_dir / raw_filename

            with open(raw_filepath, 'w', encoding='utf-8') as f:
                f.write(result.html)

            logger.info(f"✓ Saved HTML to {raw_filepath}")
            logger.info(f"  Content length: {len(result.html)} chars")
            logger.info(f"  Links found: {len(result.links.get('internal', []))} internal, {len(result.links.get('external', []))} external")

            # Save screenshot if available
            screenshot_path = None
            if take_screenshot and result.screenshot:
                screenshot_filename = f"{page_id}.png"
                screenshot_path = screenshot_dir / screenshot_filename

                # Handle base64 or bytes
                if isinstance(result.screenshot, str):
                    import base64
                    screenshot_data = base64.b64decode(result.screenshot)
                else:
                    screenshot_data = result.screenshot

                with open(screenshot_path, 'wb') as f:
                    f.write(screenshot_data)

                logger.info(f"✓ Saved screenshot to {screenshot_path}")
                screenshot_path = str(screenshot_path)

            # Get markdown from Crawl4AI (much better than using readability!)
            markdown = str(result.markdown) if hasattr(result, 'markdown') else None

            results.append({
                'html': result.html,
                'markdown': markdown,  # Direct from Crawl4AI
                'filepath': str(raw_filepath),
                'page_id': page_id,
                'url': result.url,
                'screenshot_path': screenshot_path
            })

        logger.info(f"✓ Successfully fetched {url}")
        return results

    except Exception as e:
        logger.error(f"Error fetching {url}: {type(e).__name__}: {str(e)}", exc_info=True)
        raise


def fetch_html(url: str, deep_crawl: bool = False, max_depth: int = 2) -> List[Dict[str, str]]:
    """
    Synchronous wrapper for fetch_html_async.

    Args:
        url: URL to fetch
        deep_crawl: If True, crawl the entire site following links
        max_depth: Maximum depth to crawl (only used if deep_crawl=True)

    Returns:
        List of dicts with keys: 'html', 'filepath', 'page_id', 'url', 'screenshot_path'
    """
    return asyncio.run(fetch_html_async(url, deep_crawl, max_depth))
