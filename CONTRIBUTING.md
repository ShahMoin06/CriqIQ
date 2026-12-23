# Contributing to CrickIQ

Thank you for your interest in contributing to CrickIQ! We welcome contributions from the community.

## How to Contribute

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/<your-username>/CriqIQ.git
   cd CriqIQ
   ```

3. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **Make your changes** and commit them:
   ```bash
   git add .
   git commit -m "Description of changes"
   ```

5. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Open a Pull Request** on the main repository

## Code Style

- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and modular

## Testing

Before submitting a PR:
- Run the test suite: `cd backend && pytest -q`
- Start the app and check the page you changed in a desktop and a phone-width window
- Engine changes need a test that compares against brute force or a hand-checked value

## Issues

Found a bug? Have a feature suggestion? Please open an issue on GitHub with:
- Clear description of the issue
- Steps to reproduce (for bugs)
- Expected vs actual behavior

## Questions?

Feel free to open a discussion or issue for any questions about contributing.

Thank you for making CrickIQ better.
