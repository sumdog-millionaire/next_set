# shared/

Code that more than one domain uses. Look here before writing something new, and move code here when a second domain needs it.

- [facades/](facades/README.md): one file per outside service.
- [schemas/](schemas/README.md): Pydantic shapes that pass between folders.
- [config/](config/README.md): the `config` object.
- [utils/](utils/README.md): logging and retry.
- `dependencies.py`: FastAPI dependencies, such as `current_user`.

Nothing here imports from a domain.
