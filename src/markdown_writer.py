import yaml
from pathlib import Path
from typing import Dict, Any
from .config_loader import config
from .logger import get_logger


def write_markdown_file(metadata: Dict[str, Any], markdown_body: str) -> str:
    logger = get_logger()
    logger.info(f"Writing Markdown file for page {metadata['id']}")

    try:
        base_dir = Path(__file__).parent.parent
        processed_dir = base_dir / config.get('processed_dir', './data/processed')
        processed_dir.mkdir(parents=True, exist_ok=True)

        # Create filename from page_id
        filename = f"{metadata['id']}.md"
        filepath = processed_dir / filename

        # Create YAML front matter
        front_matter = {
            'id': metadata['id'],
            'title': metadata['title'],
            'date_scraped': metadata['date_scraped'],
            'version': metadata['version'],
            'source_hash': metadata['source_hash']
        }
        
        # Add url or file_path depending on content type
        if 'url' in metadata and metadata['url']:
            front_matter['url'] = metadata['url']
        if 'file_path' in metadata and metadata['file_path']:
            front_matter['file_path'] = metadata['file_path']
        if 'content_type' in metadata:
            front_matter['content_type'] = metadata['content_type']
        if 'og_image' in metadata and metadata['og_image']:
            front_matter['og_image'] = metadata['og_image']

        # Write file with YAML front matter
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('---\n')
            yaml.dump(front_matter, f, default_flow_style=False, allow_unicode=True)
            f.write('---\n\n')
            f.write(markdown_body)

        logger.info(f"Saved Markdown to {filepath}")
        return str(filepath)

    except Exception as e:
        logger.error(f"Error writing Markdown file: {str(e)}")
        raise
