#!/usr/bin/env python3
"""
URL Discovery Script

Discovers all URLs on a website by recursively following internal links.
Uses Crawl4AI to extract links from each page.

Usage:
    python discover_urls.py https://example.com
    python discover_urls.py https://example.com --max-depth 3
    python discover_urls.py https://example.com --output urls.txt
"""

import asyncio
import argparse
import sys
from pathlib import Path
from typing import Set, List, Dict
from urllib.parse import urlparse, urljoin
from collections import deque
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from src.config_loader import config
from src.logger import get_logger


class URLDiscoverer:
    def __init__(self, start_url: str, max_depth: int = 2, output_file: str = None):
        """
        Initialize URL discoverer.

        Args:
            start_url: Starting URL to crawl from
            max_depth: Maximum depth to crawl (0 = only start URL)
            output_file: File to save discovered URLs (default: discovered_urls.txt)
        """
        self.start_url = start_url
        self.max_depth = max_depth
        self.output_file = output_file or "discovered_urls.txt"

        # Parse start URL to get domain
        parsed = urlparse(start_url)
        self.domain = parsed.netloc
        self.scheme = parsed.scheme

        # Tracking sets
        self.discovered_urls: Set[str] = set()
        self.visited_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()

        # Statistics
        self.stats = {
            'total_discovered': 0,
            'total_visited': 0,
            'total_failed': 0,
            'by_depth': {},
            'start_time': None,
            'end_time': None
        }

        self.logger = get_logger()

    def is_same_domain(self, url: str) -> bool:
        """
        Check if URL is from the same domain or subdomain.

        Examples:
            - westbahn.at matches westbahn.at ✓
            - corporate.westbahn.at matches westbahn.at ✓
            - example.com matches westbahn.at ✗
        """
        try:
            parsed = urlparse(url)
            url_domain = parsed.netloc

            # Empty netloc means relative URL - it's same domain
            if url_domain == '':
                return True

            # Exact match
            if url_domain == self.domain:
                return True

            # Check if it's a subdomain (e.g., corporate.westbahn.at)
            if url_domain.endswith('.' + self.domain):
                return True

            return False
        except:
            return False

    def normalize_url(self, url: str) -> str:
        """
        Normalize URL by removing fragments and adding scheme if missing.
        """
        # Remove fragment
        url = url.split('#')[0]

        # Add scheme if missing
        if url.startswith('//'):
            url = f"{self.scheme}:{url}"
        elif url.startswith('/'):
            url = f"{self.scheme}://{self.domain}{url}"

        # Remove trailing slash for consistency
        if url.endswith('/') and url != f"{self.scheme}://{self.domain}/":
            url = url.rstrip('/')

        return url

    def extract_links(self, result) -> List[str]:
        """Extract and filter links from crawl result."""
        links = []
        skipped_count = 0
        skipped_reasons = []

        if hasattr(result, 'links') and result.links:
            # Get internal links
            internal_links = result.links.get('internal', [])
            self.logger.debug(f"  Total internal links from Crawl4AI: {len(internal_links)}")

            for link in internal_links:
                # Extract URL from link dict
                if isinstance(link, dict):
                    url = link.get('href', '')
                else:
                    url = str(link)

                if not url:
                    skipped_count += 1
                    continue

                # Normalize URL
                normalized = self.normalize_url(url)

                # Filter to same domain
                if not self.is_same_domain(normalized):
                    skipped_count += 1
                    skipped_reasons.append(f"wrong domain: {normalized}")
                    continue

                # Skip non-HTTP schemes
                if not normalized.startswith(('http://', 'https://')):
                    skipped_count += 1
                    skipped_reasons.append(f"non-HTTP: {normalized}")
                    continue

                links.append(normalized)

            if skipped_count > 0:
                self.logger.debug(f"  Skipped {skipped_count} links")
                for reason in skipped_reasons[:5]:  # Show first 5
                    self.logger.debug(f"    - {reason}")

        return links

    async def crawl_url(self, url: str, depth: int) -> List[str]:
        """
        Crawl a single URL and extract links.

        Args:
            url: URL to crawl
            depth: Current depth level

        Returns:
            List of discovered URLs
        """
        self.logger.info(f"[Depth {depth}] Crawling: {url}")

        try:
            # Configure browser
            browser_config = BrowserConfig(
                headless=True,
                viewport_width=1920,
                viewport_height=1080,
                verbose=False
            )

            # Configure crawler
            crawler_config = CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                page_timeout=30000,  # 30 seconds
                wait_for_images=False,  # Faster, we only need links
                remove_overlay_elements=False  # Keep navigation links!
            )

            # Crawl the page
            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=url, config=crawler_config)

                if not result.success:
                    self.logger.warning(f"Failed to crawl {url}: {result.error_message}")
                    self.failed_urls.add(url)
                    self.stats['total_failed'] += 1
                    return []

                # Extract links
                links = self.extract_links(result)

                # Log statistics
                self.logger.info(f"  Found {len(links)} internal links")

                return links

        except Exception as e:
            self.logger.error(f"Error crawling {url}: {str(e)}")
            self.failed_urls.add(url)
            self.stats['total_failed'] += 1
            return []

    async def discover(self) -> Set[str]:
        """
        Discover all URLs starting from start_url using BFS.

        Returns:
            Set of all discovered URLs
        """
        self.stats['start_time'] = time.time()
        self.logger.info(f"Starting URL discovery from {self.start_url}")
        self.logger.info(f"Max depth: {self.max_depth}")
        self.logger.info(f"Target domain: {self.domain}")
        self.logger.info("=" * 60)

        # Initialize queue with start URL at depth 0
        queue = deque([(self.start_url, 0)])
        self.discovered_urls.add(self.start_url)

        while queue:
            url, depth = queue.popleft()

            # Skip if already visited
            if url in self.visited_urls:
                continue

            # Skip if exceeded max depth
            if depth > self.max_depth:
                continue

            # Mark as visited
            self.visited_urls.add(url)
            self.stats['total_visited'] += 1

            # Track depth statistics
            if depth not in self.stats['by_depth']:
                self.stats['by_depth'][depth] = 0
            self.stats['by_depth'][depth] += 1

            # Crawl and extract links
            links = await self.crawl_url(url, depth)

            # Add new links to queue
            new_links = 0
            for link in links:
                if link not in self.discovered_urls:
                    self.discovered_urls.add(link)
                    queue.append((link, depth + 1))
                    new_links += 1
                    # Log first few new links for debugging
                    if new_links <= 5:
                        self.logger.debug(f"    New: {link}")

            self.stats['total_discovered'] = len(self.discovered_urls)
            self.logger.info(f"  Added {new_links} new URLs")
            self.logger.info(f"  Progress: {len(self.visited_urls)} visited, {len(self.discovered_urls)} discovered, {len(queue)} queued")
            self.logger.info("-" * 60)

        self.stats['end_time'] = time.time()
        return self.discovered_urls

    def save_urls(self, urls: Set[str]) -> None:
        """Save discovered URLs to file."""
        sorted_urls = sorted(urls)

        output_path = Path(self.output_file)
        with open(output_path, 'w') as f:
            for url in sorted_urls:
                f.write(f"{url}\n")

        self.logger.info(f"Saved {len(sorted_urls)} URLs to {output_path}")

    def print_summary(self) -> None:
        """Print discovery summary."""
        duration = self.stats['end_time'] - self.stats['start_time']

        print("\n" + "=" * 60)
        print("URL DISCOVERY SUMMARY")
        print("=" * 60)
        print(f"Start URL:        {self.start_url}")
        print(f"Domain:           {self.domain}")
        print(f"Max Depth:        {self.max_depth}")
        print(f"Duration:         {duration:.2f} seconds")
        print()
        print(f"URLs Discovered:  {self.stats['total_discovered']}")
        print(f"URLs Visited:     {self.stats['total_visited']}")
        print(f"URLs Failed:      {self.stats['total_failed']}")
        print()
        print("URLs by Depth:")
        for depth in sorted(self.stats['by_depth'].keys()):
            count = self.stats['by_depth'][depth]
            print(f"  Depth {depth}:       {count} URLs")
        print()
        print(f"Output File:      {self.output_file}")
        print("=" * 60)

        if self.failed_urls:
            print("\nFailed URLs:")
            for url in sorted(self.failed_urls):
                print(f"  - {url}")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Discover all URLs on a website by following internal links"
    )
    parser.add_argument(
        'url',
        help='Starting URL to crawl from'
    )
    parser.add_argument(
        '--max-depth', '-d',
        type=int,
        default=2,
        help='Maximum depth to crawl (default: 2)'
    )
    parser.add_argument(
        '--output', '-o',
        default='discovered_urls.txt',
        help='Output file for discovered URLs (default: discovered_urls.txt)'
    )

    args = parser.parse_args()

    # Load config
    config.load()

    # Create discoverer
    discoverer = URLDiscoverer(
        start_url=args.url,
        max_depth=args.max_depth,
        output_file=args.output
    )

    # Discover URLs
    try:
        urls = await discoverer.discover()

        # Save results
        discoverer.save_urls(urls)

        # Print summary
        discoverer.print_summary()

        return 0

    except KeyboardInterrupt:
        print("\n\nDiscovery interrupted by user")
        if discoverer.discovered_urls:
            print(f"Saving {len(discoverer.discovered_urls)} discovered URLs...")
            discoverer.save_urls(discoverer.discovered_urls)
        return 1

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
