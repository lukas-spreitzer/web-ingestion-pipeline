#!/usr/bin/env python3
"""
Test script to verify the pipeline setup.
Run this to check if all dependencies and configurations are correct.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))


def test_imports():
    """Test if all required packages can be imported."""
    print("Testing imports...")
    try:
        import yaml
        import bs4
        import markdownify
        import openai
        from qdrant_client import QdrantClient
        from crawl4ai import AsyncWebCrawler
        print("✓ All packages imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False


def test_env_vars():
    """Test if required environment variables are set."""
    print("\nTesting environment variables...")
    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv('OPENAI_API_KEY')
    if api_key and api_key != 'your-api-key-here':
        print("✓ OPENAI_API_KEY is set")
        return True
    else:
        print("✗ OPENAI_API_KEY not set or invalid")
        print("  Create a .env file with: OPENAI_API_KEY=sk-your-key-here")
        return False


def test_qdrant():
    """Test if Qdrant Cloud is accessible."""
    print("\nTesting Qdrant connection...")
    try:
        from qdrant_client import QdrantClient
        client = QdrantClient(
            url="https://28aaf643-9b0e-4799-b940-1b67ad6c14de.us-west-2-0.aws.cloud.qdrant.io",
            api_key=os.getenv('QDRANT_API_KEY')
        )
        collections = client.get_collections()
        print("✓ Successfully connected to Qdrant Cloud")
        print(f"  Existing collections: {len(collections.collections)}")
        return True
    except Exception as e:
        print(f"✗ Cannot connect to Qdrant Cloud: {e}")
        print("  Ensure QDRANT_API_KEY is set in your .env file")
        return False


def test_config():
    """Test if configuration file exists and is valid."""
    print("\nTesting configuration...")
    try:
        from src.config_loader import config
        config.load()
        print("✓ Configuration loaded successfully")
        print(f"  Collection: {config.get('collection_name')}")
        print(f"  Chunk size: {config.get('chunk_size')}")
        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False


def test_directories():
    """Test if required directories exist."""
    print("\nTesting directories...")
    from src.config_loader import config
    config.load()

    dirs = ['raw_dir', 'processed_dir', 'chunks_dir']
    all_exist = True

    for dir_key in dirs:
        dir_path = Path(config.get(dir_key))
        if dir_path.exists():
            print(f"✓ {dir_key}: {dir_path}")
        else:
            print(f"✗ {dir_key} does not exist: {dir_path}")
            all_exist = False

    return all_exist


def main():
    """Run all tests."""
    print("="*60)
    print("Web Ingestion Pipeline - Setup Test")
    print("="*60)

    tests = [
        test_imports,
        test_env_vars,
        test_config,
        test_directories,
        test_qdrant,
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"✗ Test failed with error: {e}")
            results.append(False)

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    passed = sum(results)
    total = len(results)

    if passed == total:
        print(f"✓ All tests passed ({passed}/{total})")
        print("\nYou're ready to run the pipeline!")
        print("Try: python main.py https://example.com")
        return 0
    else:
        print(f"✗ {total - passed} test(s) failed ({passed}/{total} passed)")
        print("\nPlease fix the issues above before running the pipeline.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
