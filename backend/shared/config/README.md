# shared/config/

Builds one `config` object at startup, from the environment and the YAML files. Everything else imports it:

```python
from ..shared.config import config

config.gcp_project_id  # from .env
config.general.llm.main_model  # from config/general.yaml
```

- `settings.py`: `Settings`, one field per environment variable. `gcp_project_id` reads `APP_GCP_PROJECT_ID`.
- `yaml_loader.py`: reads one YAML file and refuses a key written twice.
- `__init__.py`: checks each YAML file against its schema and builds `config`.

A missing setting, a misspelt key or a wrong type stops the backend at startup and names the field. The steps for adding a YAML file are in [config/](../../../config/README.md).
