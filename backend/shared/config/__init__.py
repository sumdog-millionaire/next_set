"""The ``config`` singleton: the .env settings plus every config/ YAML, each checked once at startup."""

from pathlib import PurePosixPath

from ..schemas.config import General
from .settings import Settings
from .yaml_loader import CONFIG_DIR, load_yaml

# One class per YAML file in config/; a YAML file missing from here stops startup.
YAML_CLASSES = {"general.yaml": General}


class Config(Settings):
    """The .env settings plus each config/ YAML, loaded into its class."""

    general: General


def _load() -> Config:
    """Check every YAML file against its class and merge them with the settings.

    Returns:
        Config: every setting, read as config.<setting> or config.<file>.<section>.<field>.

    Raises:
        RuntimeError: config/ holds a YAML file that YAML_CLASSES does not list.
        pydantic.ValidationError: a setting is missing, or a YAML value does not fit its class.
    """
    # File paths inside config/, such as {"general.yaml"}.
    found = {path.relative_to(CONFIG_DIR).as_posix() for ext in ("*.yaml", "*.yml") for path in CONFIG_DIR.rglob(ext)}
    unchecked = found - YAML_CLASSES.keys()
    if unchecked:
        raise RuntimeError(f"config/ holds YAML with no class in backend/shared/schemas/config: {sorted(unchecked)}")
    # Each file's field is its name without folder or suffix, so wording/emails.yaml is config.emails.
    yaml_files = {
        PurePosixPath(name).stem: model.model_validate(load_yaml(name)) for name, model in YAML_CLASSES.items()
    }
    return Config(**yaml_files)


config = _load()

__all__ = ["config"]
