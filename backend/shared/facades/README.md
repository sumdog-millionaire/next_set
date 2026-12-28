# facades/

One file per outside service, named `<service>_facade.py`. A facade is a plain front for a complicated service: the rest of the code calls it and never sees the service's own SDK. To move from one provider to another, you change this one file.

- `auth_facade.py`: `verify_id_token` turns a Firebase token into an `AuthUser`.
- `blob_facade.py`: `BlobFacade` checks, writes and deletes files in one Cloud Storage bucket.
- `llm_facade.py`: `LLMFacade` asks Gemini for a typed reply (`complete`) or a streamed chat reply (`stream_chat`).

## Rules

- Import the SDK here and nowhere else.
- Take and return plain Python types or schemas from `shared/schemas/`, never an SDK's own objects.
- Raise plain Python errors or errors defined in the facade, for failures that a caller is expected to handle.
- Read limits and names from `config`, and secrets from `Settings`.
- Log the start and end of each call with `log_message`, naming the service in `dependency`.

## Adding one

1. Create `<service>_facade.py`, following the shape of `blob_facade.py`.
2. Add the service's name to `Dependency` in `utils/logging.py`.
3. Retry with `build_retry` from `utils/retry.py`, unless the SDK already retries.
A database gets a facade too. The template has none, because the right one differs by project: normally Firestore or Cloud SQL, agreed with the user first. The [main README](../../../README.md) lists the Google service to use for each need.
