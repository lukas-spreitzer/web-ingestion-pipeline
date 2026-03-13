#!/usr/bin/env python3
"""Debug script to test URL discovery"""

import asyncio
from discover_urls import URLDiscoverer

async def main():
    discoverer = URLDiscoverer("https://westbahn.at", max_depth=1)

    print(f"Domain: {discoverer.domain}")
    print(f"Scheme: {discoverer.scheme}")
    print()

    # Test normalization
    test_urls = [
        "https://westbahn.at/fragen-antworten/faq",
        "https://westbahn.at/fragen-antworten/faq/",
        "/fragen-antworten/faq",
        "https://westbahn.at/en",
        "https://corporate.westbahn.at",
    ]

    print("Testing URL normalization and filtering:")
    for url in test_urls:
        normalized = discoverer.normalize_url(url)
        is_same = discoverer.is_same_domain(normalized)
        print(f"  {url}")
        print(f"    → Normalized: {normalized}")
        print(f"    → Same domain: {is_same}")
        print()

if __name__ == "__main__":
    asyncio.run(main())
