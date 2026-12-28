# config/

The settings that ship with the code and are the same in every environment: model names, limits, wording and switches. Secrets and values that differ per environment go in `.env`.

- `general.yaml`: general settings, one section per topic.

## Adding a setting

1. Add the value to the YAML file, with a one-line comment.
2. Add the field to the file's schema in `backend/shared/schemas/config/`.
3. Read it as `config.<file>.<section>.<field>`, such as `config.general.llm.main_model`.

## Adding a file

Start with a new section in `general.yaml`. Add a file when a topic is large enough to read on its own, such as the wording of emails.

1. Create `config/<name>.yaml`.
2. Create its schema in `backend/shared/schemas/config/<name>.py` and export it from that folder's `__init__.py`.
3. In `backend/shared/config/__init__.py`, add the file to `YAML_CLASSES` and a field of the same name to `Config`.

A YAML file without a schema stops the backend at startup, so no setting goes unchecked.
