import asyncio
import hashlib
from pathlib import Path
from typing import Tuple, Dict, Optional
import requests
from pypdf import PdfReader
from .logger import get_logger


async def fetch_pdf_from_url_async(url: str) -> Tuple[bytes, str]:
    """
    Download PDF from URL asynchronously.
    
    Returns:
        Tuple of (pdf_bytes, temp_filepath)
    """
    logger = get_logger()
    logger.info(f"Downloading PDF from URL: {url}")
    
    try:
        response = requests.get(url, timeout=30, stream=True)
        response.raise_for_status()
        
        # Check content type
        content_type = response.headers.get('Content-Type', '')
        if 'application/pdf' not in content_type and not url.lower().endswith('.pdf'):
            logger.warning(f"URL may not be a PDF (Content-Type: {content_type})")
        
        pdf_bytes = response.content
        
        # Save to temporary location
        base_dir = Path(__file__).parent.parent
        raw_dir = base_dir / 'data' / 'raw'
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate temp filename from URL hash
        url_hash = hashlib.md5(url.encode()).hexdigest()
        temp_filepath = str(raw_dir / f"temp_{url_hash}.pdf")
        
        with open(temp_filepath, 'wb') as f:
            f.write(pdf_bytes)
        
        logger.info(f"Downloaded PDF to {temp_filepath}")
        return pdf_bytes, temp_filepath
        
    except Exception as e:
        logger.error(f"Error downloading PDF from URL {url}: {str(e)}")
        raise


def fetch_pdf_from_url(url: str) -> Tuple[bytes, str]:
    """Synchronous wrapper for fetch_pdf_from_url_async."""
    return asyncio.run(fetch_pdf_from_url_async(url))


def extract_pdf_text(pdf_path: str) -> str:
    """
    Extract text from a PDF file.
    
    Args:
        pdf_path: Path to PDF file (local file path)
    
    Returns:
        Extracted text as string
    """
    logger = get_logger()
    logger.info(f"Extracting text from PDF: {pdf_path}")
    
    try:
        reader = PdfReader(pdf_path)
        
        # Check if PDF is encrypted
        if reader.is_encrypted:
            logger.warning(f"PDF is encrypted, attempting to decrypt...")
            try:
                reader.decrypt("")  # Try empty password
            except Exception:
                logger.error(f"Cannot decrypt PDF: {pdf_path}")
                raise Exception(f"PDF is encrypted and cannot be decrypted: {pdf_path}")
        
        # Extract text from all pages
        text_parts = []
        for page_num, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            except Exception as e:
                logger.warning(f"Error extracting text from page {page_num}: {str(e)}")
                continue
        
        full_text = "\n\n".join(text_parts)
        logger.info(f"Extracted {len(full_text)} characters from PDF ({len(reader.pages)} pages)")
        
        return full_text
        
    except Exception as e:
        logger.error(f"Error extracting text from PDF {pdf_path}: {str(e)}")
        raise


def process_pdf(pdf_path_or_url: str, is_url: bool) -> Dict[str, str]:
    """
    Main PDF processing function. Handles both URLs and local files.
    
    Args:
        pdf_path_or_url: Either a URL or local file path
        is_url: True if pdf_path_or_url is a URL, False if local file
    
    Returns:
        Dict with keys: 'text', 'filepath', 'source_hash'
    """
    logger = get_logger()
    
    try:
        if is_url:
            # Download PDF from URL
            pdf_bytes, temp_filepath = fetch_pdf_from_url(pdf_path_or_url)
            # Extract text
            text = extract_pdf_text(temp_filepath)
            # Compute hash from bytes
            source_hash = hashlib.sha1(pdf_bytes).hexdigest()
            filepath = temp_filepath
        else:
            # Process local file
            pdf_path = Path(pdf_path_or_url)
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF file not found: {pdf_path_or_url}")
            
            # Extract text
            text = extract_pdf_text(str(pdf_path))
            # Compute hash from file
            with open(pdf_path, 'rb') as f:
                pdf_bytes = f.read()
            source_hash = hashlib.sha1(pdf_bytes).hexdigest()
            filepath = str(pdf_path)
        
        return {
            'text': text,
            'filepath': filepath,
            'source_hash': source_hash
        }
        
    except Exception as e:
        logger.error(f"Error processing PDF {pdf_path_or_url}: {str(e)}")
        raise

