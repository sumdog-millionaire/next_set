# <Project name>

<What this is and who it is for, in a sentence or two.> The stack, the layout, where code belongs and the commands are in the README, loaded here:

@README.md

## Design from first principles, with the user

This repo started from a template: a set of ideas and starting blocks, not a design. Start from what the project really needs, then decide what to build.

- **Question the need first.** Ask who needs it, what for, and what happens without it. The best feature is no feature, and the best code is no code. Suggest leaving something out whenever the project works without it.
- **Choose the architecture that suits the job.** Work it out from the need, as if the repo were empty, then keep the parts of the template that fit.
- **Replace what does not fit.** When the right design differs from what is here, change or delete what is here, and update the README and this file to match. Never bend a design around existing code, or work around that code to keep it.
- **Think it through together.** Bring the user the real choices, with the trade-offs and a recommendation, and let them decide.

Before the first build, propose the structure in one short message and agree it with the user:

1. The domains: one folder each under `backend/`.
2. The Google services it will use, including the database: one facade each.
3. The YAML files in `config/` and what each holds.
4. The kind of frontend: web, desktop, mobile or none.
5. What to remove from the template.

Then build freely inside what was agreed. Raise a later change of structure before making it, and update the README in the same change.

## Use Google's service before building our own

Where Google Cloud or Firebase provides a service, use it, so that this repo holds less code. The README's "Google's services first" table names the service for each need.

- Before writing anything a service might already do, check Google's current documentation.
- Use the service the way its documentation describes, with its own features and defaults. Its facade stays thin.
- **Ask the user** when two services could fit, when none fits well, or when the cost is unclear. Give the options and a recommendation. Bending a service to do something it was not made for, or building a replacement, is the user's decision.

## Code style

These matter more than speed or cleverness.

- **Simple.** Write the least code that does the job. Add an option, a layer or a class when something needs it today.
- **Easy to read.** Use plain names, short functions and early returns. A reader follows a function from top to bottom without jumping elsewhere.
- **Pythonic.** Use the standard library, comprehensions, `with`, dataclasses, `pathlib` and f-strings where they read more plainly.
- **Unduplicated.** Search for an existing function, schema or setting before writing one. Each fact, rule and shape has one home, and everything else imports it. Two or three plain repeated lines are still better than a clever shared helper.
- **Typed.** Every function has type hints on its arguments and its return.
- **Documented.** Every function has a docstring that states the data in and the data out, with types and shapes. A one-line docstring is enough when the signature already says the rest.
- **Commented.** Put an inline `#` comment beside any step whose reason or data shape is not obvious. Each comment is one line.

```python
def monthly_totals(orders: list[Order]) -> dict[str, float]:
    """Add up what was spent in each month.

    Args:
        orders: every order to count, in any sequence.

    Returns:
        dict[str, float]: pounds by month, such as {"2026-01": 120.5}.

    Raises:
        ValueError: an order has no date.
    """
    totals: dict[str, float] = defaultdict(float)
    for order in orders:
        totals[f"{order.date:%Y-%m}"] += order.amount  # "2026-01" sorts in date order
    return dict(totals)
```

## Rules that hold the structure together

- An outside service is reached through its facade in `backend/shared/facades/`; its SDK is imported nowhere else.
- An environment variable is read through `Settings`, and a YAML value through `config.<file>.<section>.<field>`.
- A required value has no default, so a missing one fails at startup. Errors surface; nothing hides them.
- Data that passes between folders is a Pydantic schema, never a loose dict.
- A backend log line goes through `log_message`. Secrets and personal data stay out of logs, commits and test fixtures.

## Checks and tests

Run `make lint` after changing code, and fix what it finds.

Write or run tests only when the user asks for them. This holds even where personal guidance or a skill calls for test-driven work. Without a test, confirm a change by running the code and saying what it showed. The template's own tests cover the shared code; when a change makes one out of date, tell the user.

When the user asks for tests:

- `tests/backend/` mirrors `backend/`, and a test file is named `test_<module>.py`.
- `uv run pytest` runs offline. Mark a test that reaches a live service `@pytest.mark.integration`.
- A test's name says what should happen. `pytest.raises` names the exact error type.
- A value from config is read from config, never copied into the test.

## Which guidance wins

A personal `~/.claude/CLAUDE.md` says how to work with that person. This file says how this repo is built, and wins on anything about this repo. Personal overrides for this repo go in `CLAUDE.local.md`, which git ignores.
