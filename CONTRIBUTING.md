# Contributing Guidelines

Thank you for your interest in improving the **AI-Powered Network Intrusion Detection System** academic prototype.

## Scope and Ethics

This project is strictly a **defensive network security analytics prototype**. Contributions must adhere to the following principles:

- Keep all detection logic transparent, explainable, and framed as decision-support indicators requiring human review.
- Never add offensive capabilities (port scanning, packet injection, exploitation, traffic disruption, or unauthorized monitoring).
- Never present synthetic datasets or synthetic evaluation metrics as real captured network traffic.
- Never commit secrets, credentials, virtual environments, `node_modules/`, or large binary artifacts.

## Development Workflow

1. Fork or branch from `main`.
2. Set up the Python virtual environment and install `requirements.txt`.
3. Run the ML training pipeline (`python models/train.py`) if modifying preprocessing or model code.
4. Run all automated tests with `pytest` and ensure all tests pass.
5. Verify the frontend builds cleanly (`cd frontend && npm run build`).
6. Update relevant documentation (`README.md`, `docs/`, `data/DATASET_CARD.md`).
7. Submit a clear pull request describing your changes and test results.
