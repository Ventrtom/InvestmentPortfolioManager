"""
Configuration package - imports from project root config.
"""
import sys
from pathlib import Path

# Add project root to path to import config
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from config.settings import Settings, settings

def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings

__all__ = ['get_settings', 'Settings', 'settings']
