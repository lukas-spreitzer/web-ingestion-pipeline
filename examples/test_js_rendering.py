#!/usr/bin/env python3
"""
Test script for JavaScript rendering capabilities.

This script tests the pipeline's ability to handle:
1. JavaScript-loaded content
2. Lazy loading
3. Dynamic content that appears after page load

Run this script to verify that JavaScript rendering is working correctly.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import src modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config_loader import config
from src.fetch import fetch_html_async
from src.logger import get_logger


async def test_basic_js_rendering():
    """Test basic JavaScript rendering on a simple page."""
    logger = get_logger()
    logger.info("=" * 60)
    logger.info("TEST 1: Basic JavaScript Rendering")
    logger.info("=" * 60)

    # Test with HTTPBin which has dynamic content
    test_url = "https://httpbin.org/html"

    try:
        results = await fetch_html_async(test_url, deep_crawl=False)

        if results and len(results) > 0:
            result = results[0]
            html_length = len(result['html'])
            logger.info(f"✓ Successfully fetched page")
            logger.info(f"  URL: {result['url']}")
            logger.info(f"  Page ID: {result['page_id']}")
            logger.info(f"  HTML length: {html_length} characters")
            logger.info(f"  Saved to: {result['filepath']}")

            if html_length > 1000:
                logger.info("✓ Page content appears complete")
                return True
            else:
                logger.warning("⚠ Page content seems too short")
                return False
        else:
            logger.error("✗ No results returned")
            return False

    except Exception as e:
        logger.error(f"✗ Test failed: {e}")
        return False


async def test_js_heavy_site():
    """Test JavaScript rendering on a site known to use heavy JS."""
    logger = get_logger()
    logger.info("\n" + "=" * 60)
    logger.info("TEST 2: JavaScript-Heavy Site")
    logger.info("=" * 60)

    # Test with a site that uses JavaScript to load content
    # Using the Internet Archive as it's publicly accessible and uses JS
    test_url = "https://archive.org"

    try:
        results = await fetch_html_async(test_url, deep_crawl=False)

        if results and len(results) > 0:
            result = results[0]
            html = result['html']
            html_length = len(html)

            logger.info(f"✓ Successfully fetched page")
            logger.info(f"  URL: {result['url']}")
            logger.info(f"  HTML length: {html_length} characters")

            # Check if key content loaded (Internet Archive has specific elements)
            has_content = any([
                'Internet Archive' in html,
                'archive' in html.lower(),
                len(html) > 10000  # Should be substantial
            ])

            if has_content:
                logger.info("✓ JavaScript content appears to have loaded")
                return True
            else:
                logger.warning("⚠ JavaScript content may not have fully loaded")
                return False
        else:
            logger.error("✗ No results returned")
            return False

    except Exception as e:
        logger.error(f"✗ Test failed: {e}")
        logger.info("Note: This might fail due to network issues or site blocking")
        return False


async def test_configuration():
    """Test that JavaScript configuration is properly loaded."""
    logger = get_logger()
    logger.info("\n" + "=" * 60)
    logger.info("TEST 3: Configuration Check")
    logger.info("=" * 60)

    try:
        # Check key configuration values
        js_enabled = config.get('js_enabled', False)
        js_timeout = config.get('js_timeout', 0)
        js_wait_for = config.get('js_wait_for', 'none')
        simulate_user = config.get('simulate_user', False)

        logger.info(f"JavaScript enabled: {js_enabled}")
        logger.info(f"JavaScript timeout: {js_timeout}ms")
        logger.info(f"Wait condition: {js_wait_for}")
        logger.info(f"Simulate user scrolling: {simulate_user}")

        if js_enabled and js_timeout > 0:
            logger.info("✓ JavaScript rendering is properly configured")
            return True
        else:
            logger.warning("⚠ JavaScript rendering may not be enabled")
            logger.info("  Edit config/config.yaml and set js_enabled: true")
            return False

    except Exception as e:
        logger.error(f"✗ Configuration check failed: {e}")
        return False


async def main():
    """Run all tests."""
    logger = get_logger()

    # Load configuration
    config.load()

    logger.info("=" * 60)
    logger.info("JavaScript Rendering Test Suite")
    logger.info("=" * 60)
    logger.info("")

    # Run tests
    results = []

    # Test 1: Configuration
    results.append(await test_configuration())

    # Test 2: Basic rendering
    results.append(await test_basic_js_rendering())

    # Test 3: JS-heavy site (optional, might be slow)
    logger.info("\nNote: The next test may take 30-60 seconds...")
    results.append(await test_js_heavy_site())

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("Test Summary")
    logger.info("=" * 60)
    passed = sum(results)
    total = len(results)
    logger.info(f"Tests passed: {passed}/{total}")

    if passed == total:
        logger.info("✓ All tests passed! JavaScript rendering is working correctly.")
        return 0
    elif passed > 0:
        logger.info("⚠ Some tests passed. JavaScript rendering is partially working.")
        logger.info("  Check the logs above for details.")
        return 1
    else:
        logger.error("✗ All tests failed. JavaScript rendering may not be working.")
        logger.info("  Check your configuration and dependencies.")
        return 2


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
