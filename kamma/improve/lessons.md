# Lessons about the skill

- 2027-01-01, from dpd-pali-courses 4fb4b70c, adapt: a plain `git commit` lets pre-commit set the unstaged changes of all sessions aside while the checks run, and an edit saved in that time can be lost (reproduced in a throwaway repo). There the skill now runs `uv run pre-commit run --files <files>` first, then `git add <files>`, then `git commit --no-verify -m "<message>" -- <files>`. Here the plain commits stand in `apply.md`, `improve.md` and `pipeline.md`.
