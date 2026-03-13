#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config_loader import config
from src.logger import get_logger
from src.pipeline import run_pipeline


def main():
    # Load environment variables
    load_dotenv()

    # Parse arguments
    parser = argparse.ArgumentParser(description='Web Ingestion Pipeline')
    parser.add_argument('urls', nargs='*', help='URLs to process (PDF URLs detected automatically)')
    parser.add_argument('--file', '-f', help='File containing URLs (one per line)')
    parser.add_argument('--pdf', '-p', nargs='+', help='Local PDF file path(s) to process')
    parser.add_argument('--pdf-file', help='File containing PDF paths/URLs (one per line)')
    parser.add_argument('--config', '-c', help='Path to config file')
    parser.add_argument('--deep-crawl', '-d', action='store_true', 
                       help='Crawl entire site following links from starting URL(s)')
    parser.add_argument('--max-depth', type=int, default=None,
                       help='Maximum crawl depth (overrides config, only used with --deep-crawl)')
    args = parser.parse_args()

    # Load configuration
    if args.config:
        config.load(args.config)
    else:
        config.load()

    # Initialize logger
    logger = get_logger()

    # Collect URLs
    urls = []
    if args.urls:
        urls.extend(args.urls)

    if args.file:
        try:
            with open(args.file, 'r') as f:
                file_urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                urls.extend(file_urls)
        except Exception as e:
            logger.error(f"Error reading URL file: {str(e)}")
            sys.exit(1)

    # Collect PDF files
    pdfs = []
    if args.pdf:
        pdfs.extend(args.pdf)

    if args.pdf_file:
        try:
            with open(args.pdf_file, 'r') as f:
                file_pdfs = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                pdfs.extend(file_pdfs)
        except Exception as e:
            logger.error(f"Error reading PDF file: {str(e)}")
            sys.exit(1)

    if not urls and not pdfs:
        logger.error("No URLs or PDFs provided. Use --help for usage information.")
        sys.exit(1)

    # Determine deep crawl settings
    deep_crawl = args.deep_crawl or config.get('deep_crawl', False)
    max_depth = args.max_depth if args.max_depth is not None else config.get('max_crawl_depth', 2)
    
    if deep_crawl:
        logger.info(f"Deep crawl enabled: will crawl entire sites (max_depth={max_depth})")

    # Run pipeline
    logger.info(f"Starting pipeline with {len(urls)} URLs and {len(pdfs)} PDFs")
    results = run_pipeline(url_list=urls, pdf_list=pdfs, deep_crawl=deep_crawl, max_depth=max_depth)

    # Print summary
    print("\n" + "="*60)
    print("PIPELINE SUMMARY")
    print("="*60)
    for result in results:
        status_icon = "✓" if result['status'] == 'success' else "⊗" if result['status'] == 'failed' else "⊘"
        # Display URL or file_path
        display_name = result.get('url') or result.get('file_path', 'Unknown')
        print(f"{status_icon} {display_name}")
        if result['status'] == 'success':
            print(f"  Title: {result['title']}")
            print(f"  Chunks: {result['chunks']}")
        elif result['status'] == 'failed':
            print(f"  Error: {result['error']}")
        elif result['status'] == 'skipped':
            print(f"  Reason: {result['reason']}")
        print()

    print("="*60)


if __name__ == '__main__':
    main()
