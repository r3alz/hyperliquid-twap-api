# Contributing to Hyperliquid TWAP Indexer

Thank you for your interest in contributing to the Hyperliquid TWAP Indexer! This document provides guidelines and instructions for contributing.

## 🌟 Ways to Contribute

- **Bug Reports**: Found a bug? Open an issue with details
- **Feature Requests**: Have an idea? We'd love to hear it
- **Code Contributions**: Submit a pull request
- **Documentation**: Help improve our docs
- **Testing**: Test the API and report issues
- **Integration Examples**: Share how you're using the API

## 🐛 Reporting Bugs

When reporting bugs, please include:

1. **Description**: Clear description of the issue
2. **Steps to Reproduce**: Detailed steps to reproduce the bug
3. **Expected Behavior**: What you expected to happen
4. **Actual Behavior**: What actually happened
5. **Environment**:
   - OS and version
   - Python version
   - Docker version (if applicable)
   - Database version
6. **Logs**: Relevant error messages or logs

## 💡 Feature Requests

When requesting features, please include:

1. **Use Case**: Describe the problem you're trying to solve
2. **Proposed Solution**: Your idea for solving it
3. **Alternatives**: Any alternative solutions you've considered
4. **Additional Context**: Any other relevant information

## 🔧 Development Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Docker & Docker Compose (optional but recommended)
- Git

### Local Development Setup

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/yourusername/hyperliquid-twap-api.git
   cd hyperliquid-twap-api
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up PostgreSQL**
   ```bash
   # Create database
   createdb hyperliquid_twaps

   # Or use Docker
   docker run -d \
     --name twap-postgres \
     -e POSTGRES_USER=twap_user \
     -e POSTGRES_PASSWORD=twap_password \
     -e POSTGRES_DB=hyperliquid_twaps \
     -p 5432:5432 \
     postgres:15-alpine
   ```

5. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

6. **Initialize database**
   ```bash
   python -c "from app.database import init_db; init_db()"
   ```

7. **Run the API**
   ```bash
   uvicorn app.main:app --reload
   ```

### Running Tests

```bash
# Run API tests
python test_api.py

# Test data sync (without actually syncing)
python sync.py list --prefix 20240101
```

## 📝 Code Style

We follow PEP 8 style guidelines with some modifications:

- **Line Length**: 100 characters max (not 79)
- **Docstrings**: Use triple double quotes `"""`
- **Type Hints**: Use type hints for function arguments and return values
- **Imports**: Group imports (stdlib, third-party, local)

### Example

```python
"""Module docstring explaining the purpose."""
from typing import List, Optional
from datetime import datetime

from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import TWAPFill


def get_user_twaps(
    user_address: str,
    db: Session,
    start_time: Optional[int] = None
) -> List[TWAPFill]:
    """
    Fetch TWAP fills for a user.

    Args:
        user_address: Ethereum wallet address
        db: Database session
        start_time: Optional start timestamp in milliseconds

    Returns:
        List of TWAP fill records
    """
    query = db.query(TWAPFill).filter(TWAPFill.user == user_address)

    if start_time:
        query = query.filter(TWAPFill.time >= start_time)

    return query.all()
```

## 🚀 Pull Request Process

1. **Create a Branch**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

2. **Make Your Changes**
   - Write clear, concise commit messages
   - Keep commits focused and atomic
   - Add tests if applicable
   - Update documentation if needed

3. **Test Your Changes**
   ```bash
   # Start the services
   docker-compose up -d

   # Run tests
   python test_api.py

   # Manual testing
   curl http://localhost:8000/health
   ```

4. **Commit Your Changes**
   ```bash
   git add .
   git commit -m "feat: add support for XYZ"
   ```

   **Commit Message Format:**
   - `feat:` New feature
   - `fix:` Bug fix
   - `docs:` Documentation changes
   - `refactor:` Code refactoring
   - `test:` Adding tests
   - `chore:` Maintenance tasks

5. **Push to Your Fork**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Open a Pull Request**
   - Go to the original repository
   - Click "New Pull Request"
   - Select your fork and branch
   - Fill in the PR template

### Pull Request Guidelines

- **Title**: Clear, descriptive title
- **Description**: Explain what and why, not how
- **Testing**: Describe how you tested your changes
- **Screenshots**: Include if relevant (UI changes)
- **Breaking Changes**: Clearly mark any breaking changes
- **Documentation**: Update docs if needed

## 🏗️ Project Structure

```
hyperliquid-twap-api/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI application
│   ├── config.py        # Configuration management
│   ├── database.py      # Database setup
│   ├── models.py        # SQLAlchemy models
│   ├── schemas.py       # Pydantic schemas
│   └── fetcher.py       # S3 data fetching logic
├── sync.py              # CLI sync tool
├── scheduler.py         # Cron scheduler
├── test_api.py          # API tests
├── requirements.txt     # Python dependencies
├── Dockerfile           # Docker image
├── docker-compose.yml   # Docker services
└── README.md            # Main documentation
```

## 🔍 Areas for Contribution

### High Priority

- [ ] Add comprehensive unit tests
- [ ] Implement rate limiting
- [ ] Add authentication/API keys
- [ ] Improve error handling
- [ ] Add monitoring/metrics
- [ ] Performance optimization

### Medium Priority

- [ ] CSV export endpoint
- [ ] WebSocket support for real-time updates
- [ ] Historical price data integration
- [ ] Multi-chain support
- [ ] Admin dashboard
- [ ] Data validation improvements

### Low Priority

- [ ] GraphQL API
- [ ] Mobile app examples
- [ ] More integration examples
- [ ] Alternative database support (MySQL, MongoDB)
- [ ] Kubernetes deployment configs

## 🧪 Testing Guidelines

When adding new features:

1. **Test API Endpoints**
   - Test success cases
   - Test error cases
   - Test edge cases
   - Test with invalid input

2. **Test Data Fetching**
   - Test with sample S3 data
   - Test error handling
   - Test decompression
   - Test data parsing

3. **Test Database Operations**
   - Test inserts
   - Test queries
   - Test indexes
   - Test constraints

## 📚 Documentation

When updating documentation:

- Keep it clear and concise
- Include code examples
- Update API_EXAMPLES.md for new endpoints
- Update README.md for major changes
- Add comments for complex code

## 🤝 Community Guidelines

- Be respectful and inclusive
- Welcome newcomers
- Provide constructive feedback
- Focus on the issue, not the person
- Assume good intentions

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## ❓ Questions?

- Open an issue for questions
- Check existing issues and PRs
- Read the documentation

## 🙏 Thank You!

Your contributions help make this project better for everyone in the Hyperliquid community!
