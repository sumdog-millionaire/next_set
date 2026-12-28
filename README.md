# <Project name>

<What this is and who it is for, in a sentence or two.>

## Starting a project from this template

Delete this section once these are done.

1. Agree the structure with the user, as `CLAUDE.md` describes, and remove what the project does not need.
2. Fill in the `<...>` placeholders here and in `CLAUDE.md`, and set the name and description in `pyproject.toml`.
3. Create a Google Cloud project with Firebase added, turn on a sign-in method in Firebase Auth, and add a web app.
4. Sign in to Google once per machine: `gcloud auth application-default login`. Cloud Run signs itself in.
5. Run `make setup`, then fill in `.env` and `frontend/.env.local`.

To use `LLMFacade`, turn on the Vertex AI API in the project. To use `BlobFacade`, create a Cloud Storage bucket.

What belongs in the template itself: anything built the same way every time, needed by about nine projects in ten, or chosen only by taste. Anything with several good answers is left out, which is why there is no database facade.

## Stack

| Layer | Technology |
|---|---|
| Frontend | Vite, React, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | FastAPI (Python) |
| Sign-in | Firebase Auth: the frontend signs in, the backend checks the token |
| Models | Gemini on Vertex AI, through `LLMFacade` (PydanticAI) |
| Files | Google Cloud Storage, through `BlobFacade` |
| Logs | JSON lines, which Cloud Run sends to Cloud Logging |
| Packages | uv (Python), npm (Node) |
| Tests | pytest, Playwright |
| Hosting | Backend on Cloud Run (`Dockerfile`), frontend on Firebase Hosting |

## How we design

We start from what the project really needs, not from what the repo already has. The best feature is no feature, and the best code is no code, so each part has to earn its place. The architecture is the one that suits the job. The layout below is a starting point, and we change or delete any part that does not fit rather than work around it.

## Google's services first

Where Google Cloud or Firebase provides a service, this project uses it rather than building its own. Every service we reuse is code this repo does not have to hold, test or fix.

| Need | Use |
|---|---|
| Sign-in and user accounts | Firebase Auth |
| Database | Firestore for documents, Cloud SQL (Postgres) for related tables |
| Files | Cloud Storage |
| Models | Vertex AI |
| Secrets when deployed | Secret Manager |
| Work on a schedule | Cloud Scheduler |
| Work in the background | Cloud Tasks, or Pub/Sub when several parts listen |
| Logs and errors | Cloud Logging and Error Reporting |

Each service is used the way its documentation describes, behind a thin facade. When it is unclear which service fits, or none does, the choice is the user's.

## How the backend is layered

| Level | Lives in | Purpose |
|---|---|---|
| **L1: Domain** | `backend/<domain>/` | The project's own logic: API routes and jobs. |
| **L0.5: Shared shapes** | `backend/shared/schemas/`, `backend/shared/dependencies.py` | Pydantic schemas and helpers that two or more domains use. |
| **L0: Facade** | `backend/shared/facades/<service>_facade.py` | One outside service. To swap the service, change only its facade. |

Domains import from L0.5 and L0. Domains do not import from each other: what two of them need moves to `shared/`. Facades take and return shared schemas, and never import a domain.

### Where code belongs

- **A call to an outside service?** Its facade in `backend/shared/facades/`.
- **A secret, or a value that differs per environment?** `.env`, read by `backend/shared/config/settings.py`.
- **Any other setting?** `config/*.yaml`, with its schema in `backend/shared/schemas/config/`.
- **A schema two or more domains use?** `backend/shared/schemas/`. Only one domain? `backend/<domain>/schemas.py`.
- **An HTTP endpoint?** `backend/<domain>/api.py`, registered in `backend/main.py`, protected with `Depends(current_user)`.
- **A one-off script?** `scripts/`.
- **A basic UI element, such as a button?** `frontend/src/components/ui/`, added with `npx shadcn@latest add <name>`.
- **UI built from those?** `frontend/src/components/<feature>/`.

## Structure

```
backend/                 FastAPI app
  main.py                /health, /me and every domain's router
  shared/
    facades/             L0: one file per outside service (auth, blob, llm)
    schemas/             L0.5: Pydantic shapes that cross folders, and one per YAML file
    config/              builds the `config` object from .env and config/*.yaml
    utils/               logging and retry
    dependencies.py      current_user, for protected endpoints
  <domain>/              L1: one folder per domain
config/                  YAML settings, deployed with the code
frontend/                Vite and React
  src/components/ui/     shadcn components
  src/components/<feature>/
  src/lib/               API client and Firebase setup
scripts/                 one-off scripts, not deployed
tests/                   tests/backend/ mirrors backend/
data/                    local data, ignored by git
```

Each folder has a `README.md` that says what belongs in it.

## Code style

Simple, easy to read, Pythonic and unduplicated. Every function has type hints and a docstring that states the data in and the data out, with types and shapes. Inline `#` comments explain each step that is not obvious. `CLAUDE.md` has the full rules and an example.

## Commands

```bash
make help                       # every command
make dev                        # backend on :8020, frontend on :5173
make format                     # tidy the Python code
make lint                       # find mistakes; run this after changing code

# Tests, only when the user asks for them
make test                       # offline backend tests
uv run pytest -m integration    # backend tests that reach live services
cd frontend && npm run test:e2e # browser test
```

There is no CI/CD (checks or deployment that run by themselves on each push), because most projects do not need it. If the user asks for CI/CD, agree what it should do first: a GitHub Actions workflow that runs `make lint` is the usual start, and Cloud Run can deploy from the repo.

`npm audit` reports a problem in `@grpc/grpc-js`. Firebase pins that old version for Node.js, and it never reaches the browser, so leave it until Firebase raises the pin.
