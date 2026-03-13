#!/usr/bin/env python3
"""Test to see ALL links Crawl4AI finds vs what we extract"""

import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from urllib.parse import urlparse

async def main():
    browser_config = BrowserConfig(headless=True, verbose=False)
    crawler_config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS, page_timeout=30000)

    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun('https://westbahn.at', config=crawler_config)

        internal_links = result.links.get('internal', [])
        print(f'Total internal links: {len(internal_links)}\\n')

        domain = 'westbahn.at'

        kept_links = []
        skipped_links = []

        for i, link in enumerate(internal_links, 1):
            url = link.get('href', '')
            text = link.get('text', '')[:50]

            # Normalize
            normalized = url.split('#')[0]  # Remove fragment
            if normalized.endswith('/') and normalized != f"https://{domain}/":
                normalized = normalized.rstrip('/')

            # Check domain
            parsed = urlparse(normalized)
            url_domain = parsed.netloc

            is_same_domain = (
                url_domain == '' or
                url_domain == domain or
                url_domain.endswith('.' + domain)
            )

            is_http = normalized.startswith(('http://', 'https://'))

            if is_same_domain and is_http:
                kept_links.append(normalized)
                status = '✓ KEPT'
            else:
                skipped_links.append((normalized, f"domain={url_domain}, same={is_same_domain}, http={is_http}"))
                status = '✗ SKIP'

            print(f'{i:2d}. [{status}] {normalized}')
            if text:
                print(f'     Text: "{text}"')

        print(f'\\n\\n=== SUMMARY ===')
        print(f'Total links: {len(internal_links)}')
        print(f'Kept: {len(kept_links)}')
        print(f'Skipped: {len(skipped_links)}')

        print(f'\\n=== FAQ LINKS ===')
        faq = [l for l in kept_links if 'fragen' in l.lower()]
        if faq:
            for f in faq:
                print(f'  - {f}')
        else:
            print('  NO FAQ LINKS FOUND!')

asyncio.run(main())
