# schemas/

The Pydantic shapes that pass between folders. A shape has one definition, so every folder agrees on the data and a wrong field fails at once.

- `_base.py`: `FrozenModel`, which every schema here extends. It refuses unknown fields and cannot be changed after it is built.
- `auth_user.py`: the signed-in user.
- `llm.py`: one turn of a conversation with a model.
- `config/`: one file per YAML file in the top-level `config/`.

## Rules

- A schema that two or more domains use lives here. A schema that one domain uses lives in `backend/<domain>/schemas.py`.
- Name one file per subject, such as `order.py`.
- Use `Literal` for a field with a fixed set of values.
- Comment a field when its name does not say its unit, format or source.
