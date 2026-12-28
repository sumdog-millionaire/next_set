"""Loader for the YAML files in the top-level config/ folder."""

from pathlib import Path
from typing import Any

import yaml

# The repo's top-level config/ folder; parents[3] of this file is the repo root.
CONFIG_DIR = Path(__file__).resolve().parents[3] / "config"


def _refuse_repeated_keys(node: yaml.Node | None, name: str) -> None:
    """Check that no mapping in a YAML file writes the same key twice.

    Args:
        node: the parsed file, or one part of it; None for an empty file.
        name: the file's path inside config/, for the error message.

    Raises:
        ValueError: names the file, the key and the line of the second one.
    """
    if isinstance(node, yaml.MappingNode):
        seen: set[str] = set()
        # node.value is a list of (key node, value node) pairs, in file order.
        for key, value in node.value:
            if key.value in seen:
                line = key.start_mark.line + 1  # YAML counts lines from 0
                raise ValueError(f"config/{name} writes the key {key.value} twice; the second is at line {line}")
            seen.add(key.value)
            _refuse_repeated_keys(value, name)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            _refuse_repeated_keys(item, name)


def load_yaml(name: str) -> dict[str, Any]:
    """Load one YAML file from config/.

    Args:
        name: the file's path inside config/, such as "general.yaml".

    Returns:
        dict[str, Any]: the file's sections by name, such as {"llm": {"location": "global", ...}}.

    Raises:
        FileNotFoundError: the file does not exist.
        ValueError: the file writes a key twice.
    """
    text = (CONFIG_DIR / name).read_text(encoding="utf-8")
    # safe_load silently keeps the last of two repeated keys, so repeats are refused first.
    _refuse_repeated_keys(yaml.compose(text), name)
    return yaml.safe_load(text)
