# Agent instructions

## GitHub access

- By default, this agent has no GitHub API token.
- Public repositories can be read, but commits cannot be pushed and pull requests cannot be created.
- Write access requires a GitHub token supplied by the user through `credentials.duckdb`.
- Do not attempt GitHub write operations without explicit user authorization and credentials.

## Git workflow

- Never commit or push directly to `main`, `master`, or `release`.
- Name branches `<type>/<short-description>` using conventional prefixes such as `chore/`, `docs/`, `fix/`, and `feat/`; use the same convention for commit messages.
- Create feature branches with no upstream: `git switch --no-track -c <branch> origin/main`.
- Never use plain `git push`; always push explicitly: `git push -u origin <branch>`.
- Before committing and pushing, verify the current branch with `git branch --show-current`.
- Open a pull request for every change; merge through PR review.
- If something was accidentally pushed to `main`, stop and ask before rewriting history.
