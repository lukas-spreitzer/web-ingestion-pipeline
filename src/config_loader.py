import yaml
import os
from pathlib import Path
from typing import Dict, Any


class Config:
    _instance = None
    _config: Dict[str, Any] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    def load(self, config_path: str = None):
        if not config_path:
            base_dir = Path(__file__).parent.parent
            config_path = base_dir / "config" / "config.yaml"

        with open(config_path, 'r') as f:
            self._config = yaml.safe_load(f)

        # Ensure directories exist
        base_dir = Path(__file__).parent.parent
        for dir_key in ['data_dir', 'raw_dir', 'processed_dir', 'chunks_dir']:
            if dir_key in self._config:
                dir_path = base_dir / self._config[dir_key]
                dir_path.mkdir(parents=True, exist_ok=True)

        # Ensure log directory exists
        log_file = base_dir / self._config.get('log_file', './logs/pipeline.log')
        log_file.parent.mkdir(parents=True, exist_ok=True)

        return self._config

    def get(self, key: str, default=None):
        return self._config.get(key, default)

    def __getitem__(self, key: str):
        return self._config[key]


# Global config instance
config = Config()
