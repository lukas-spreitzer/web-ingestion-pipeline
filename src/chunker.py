import re
import yaml
from pathlib import Path
from typing import List, Dict, Any
from .config_loader import config
from .logger import get_logger


def chunk_markdown(file_path: str) -> List[Dict[str, Any]]:
    logger = get_logger()
    logger.info(f"Chunking Markdown file: {file_path}")

    try:
        # Read the markdown file
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split front matter and body
        parts = content.split('---', 2)
        if len(parts) >= 3:
            front_matter_str = parts[1]
            markdown_body = parts[2].strip()
            front_matter = yaml.safe_load(front_matter_str)
        else:
            logger.error("Invalid Markdown file format: missing front matter")
            raise ValueError("Invalid Markdown file format")

        # Get chunking configuration
        chunk_size = config.get('chunk_size', 1000)
        chunk_overlap = config.get('chunk_overlap', 100)

        # Split by natural boundaries (paragraphs, headings)
        chunks = []
        current_chunk = ""
        chunk_number = 0

        # Split by double newlines (paragraphs)
        paragraphs = re.split(r'\n\n+', markdown_body)

        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue

            # If adding this paragraph would exceed chunk size
            if len(current_chunk) + len(paragraph) > chunk_size and current_chunk:
                # Save current chunk
                chunks.append({
                    'number': chunk_number,
                    'content': current_chunk.strip(),
                    'metadata': {
                        'id': front_matter['id'],
                        'chunk': chunk_number,
                        'url': front_matter.get('url'),
                        'title': front_matter.get('title'),
                        'og_image': front_matter.get('og_image'),
                        'source_hash': front_matter.get('source_hash'),
                        'source_file': Path(file_path).name
                    }
                })
                chunk_number += 1

                # Start new chunk with overlap
                if chunk_overlap > 0:
                    overlap_text = current_chunk[-chunk_overlap:]
                    current_chunk = overlap_text + "\n\n" + paragraph
                else:
                    current_chunk = paragraph
            else:
                # Add to current chunk
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph

        # Add last chunk if there's remaining content
        if current_chunk.strip():
            chunks.append({
                'number': chunk_number,
                'content': current_chunk.strip(),
                'metadata': {
                    'id': front_matter['id'],
                    'chunk': chunk_number,
                    'url': front_matter.get('url'),
                    'title': front_matter.get('title'),
                    'og_image': front_matter.get('og_image'),
                    'source_file': Path(file_path).name
                }
            })

        # Save chunks to files
        base_dir = Path(__file__).parent.parent
        chunks_dir = base_dir / config.get('chunks_dir', './data/chunks')
        chunks_dir.mkdir(parents=True, exist_ok=True)

        for chunk in chunks:
            chunk_filename = f"{front_matter['id']}_{chunk['number']}.md"
            chunk_filepath = chunks_dir / chunk_filename

            chunk_meta = {k: v for k, v in chunk['metadata'].items() if v is not None}
            with open(chunk_filepath, 'w', encoding='utf-8') as f:
                f.write('---\n')
                yaml.dump(chunk_meta, f, default_flow_style=False, allow_unicode=True)
                f.write('---\n\n')
                f.write(chunk['content'])

            chunk['file_path'] = str(chunk_filepath)

        logger.info(f"Created {len(chunks)} chunks")
        return chunks

    except Exception as e:
        logger.error(f"Error chunking Markdown: {str(e)}")
        raise
