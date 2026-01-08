"""
Configuration settings module - delegates to project root config.
"""
# Re-export everything from the parent __init__ which imports from project root
from . import get_settings, Settings, settings

# Make settings attributes directly accessible from this module
_settings = settings

def __getattr__(name):
    """
    Forward attribute access to the settings instance.

    Handles both UPPER_CASE properties and snake_case aliases.
    """
    # First try direct attribute access
    if hasattr(_settings, name):
        return getattr(_settings, name)

    # Try UPPER_CASE version (for snake_case input)
    upper_name = name.upper()
    if hasattr(_settings, upper_name):
        return getattr(_settings, upper_name)

    # Try snake_case version (for UPPER_CASE input)
    lower_name = name.lower()
    if hasattr(_settings, lower_name):
        return getattr(_settings, lower_name)

    # Attribute not found
    raise AttributeError(f"module 'src.config.settings' has no attribute '{name}'")

__all__ = ['get_settings', 'Settings', 'settings']
