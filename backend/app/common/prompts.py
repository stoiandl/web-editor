"""Utility to load prompt templates from YAML files."""

from pathlib import Path

import yaml


def load_prompts(yaml_path: str | Path) -> dict[str, str]:
    """Load prompts from a YAML file.

    Args:
        yaml_path: Path to the YAML file containing prompt templates.

    Returns:
        Dictionary mapping prompt names to prompt strings.
    """
    path = Path(yaml_path)
    with path.open() as f:
        data = yaml.safe_load(f)
    return data
