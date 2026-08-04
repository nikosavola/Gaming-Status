# Contributing to Gaming Status

Thanks for taking the time to contribute! This is a HACS custom integration for Home Assistant, maintained in spare time, so keeping changes small and focused helps a lot.

## Proposing a change

1. **Open an issue first** for anything non-trivial (new feature, behavior change, new platform support) so it can be discussed before you put work into it. Bug fixes and small tweaks can go straight to a pull request.
2. **Fork the repo and branch from `main`.**
3. Keep the PR focused on one change. Unrelated cleanups make review harder and are best split out.
4. Describe *what* changed and *why* in the PR description, and link the related issue if there is one.

## Testing your change

As test coverage grows, please still describe in your PR how you manually tested the change, since some parts of the integration are easiest to verify against a live Home Assistant instance with real (or mocked) Steam/Xbox/PlayStation/Discord/Playnite data. Useful things to include:

- Home Assistant version and installation method (HACS / manual) you tested against.
- Which platform(s) you exercised (Steam, Xbox, PlayStation, Discord, Playnite, Custom PC).
- Steps you took and what you observed (e.g. sensor states, notifications, dashboard behavior) before and after your change.
- Any relevant log output, especially for anything touching session/state tracking.

If you're able to add or extend automated tests for the area you're touching, that's very welcome too.

## CI checks

Every push and pull request against `main` runs the checks defined in [`.github/workflows/validate.yaml`](.github/workflows/validate.yaml):

- **HACS validation** – confirms the repo still meets HACS integration requirements.
- **Python syntax check** – `flake8` run against `custom_components/gaming_status` for syntax errors.
- **Hassfest** – Home Assistant's own manifest/translation validation.

Please make sure these pass before requesting review. If a check fails and you're not sure why, feel free to ask in the PR.

## Code style

Try to match the existing style and structure of the file you're editing (naming, logging, config flow patterns, etc.) rather than introducing a new convention.
