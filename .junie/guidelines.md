# Rules for coding agents in this repository

- Never add match data, or any file built from it, to git. Check `git diff --cached --name-only` before every commit.
- The data repo sits next to this one. Read its path from `STL_DATA_DIR`, defaulting to `../stl-hackathon-2026-grid-starter`.
- Do not upload the data, or paste raw envelopes into a chat.
- Model inputs may use only what was logged at or before time t. `test_the_future_never_leaks` must pass.
- Do not edit `types.py`, `yard.py` or anything in `tests/` to make a test pass.
- One work package per change. Run `pytest` before finishing.
