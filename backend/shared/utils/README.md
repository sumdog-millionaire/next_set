# utils/

Small helpers that every layer uses.

- `logging.py`: `log_message` writes every backend log line. In development, lines go to the console and `logs/app.jsonl`. When deployed, they go to Cloud Logging as JSON.
- `retry.py`: `build_retry` makes a decorator that retries a call and logs each attempt.

```python
log_message("export_finished", status="completed", detail="The export is ready", queryable={"rows": 12})
```

A helper belongs here when it has no business logic and at least two callers. Name the file after what it does.
