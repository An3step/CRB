# Project Tests Summary

## Quick Start

### Backend Tests
```bash
cd back-end
pip install -r requirements-test.txt
pytest tests/ -v
```

### Frontend Tests
```bash
cd front-end
npm install
npm run test
```

---

## Test Structure

### Backend Tests (`back-end/tests/`)

| File | Type | Coverage | Mocks |
|------|------|----------|-------|
| `conftest.py` | Fixtures | N/A | HuggingFace Client, group_small_chunks |
| `test_ai_interfaces_unit.py` | Unit | AI prompt logic, streaming, bold flag | ✅ HF InferenceClient |
| `test_file_parser_unit.py` | Unit | File format detection, parsing | ❌ None |
| `test_main_integration.py` | Integration | API endpoints, header parsing | ✅ HF Client, DAOs (partial) |

**Key Points**:
- Mocks external API (HuggingFace) to avoid rate limits and costs
- Tests parameter flow: UI → headers → backend → AI
- Tests bold highlighting flag propagation
- Tests streaming response behavior

### Frontend Tests (`front-end/tests/`)

| File | Type | Coverage | Mocks |
|------|------|----------|-------|
| `FileUpload.test.tsx` | Unit | File selection, drag-drop, UI states | ✅ fetch, localStorage |
| `ProcessingModal.test.tsx` | Unit | Form options, validation, callbacks | ✅ onSubmit, onClose |
| `FileUpload.integration.test.tsx` | Integration | Complete upload flow, streaming | ✅ fetch (streaming responses) |

**Key Points**:
- Mocks network calls (fetch) to test without backend
- Tests user interactions: file selection, modal options, form submission
- Tests streaming response parsing
- Tests influential parts flag header generation

---

## What's Tested

### ✅ Backend Coverage

1. **AI Interfaces**
   - Stylistic summary prompt construction with bold flag
   - Quick summary time budget calculation
   - Streaming partial yield behavior
   - Error handling and partial result wrapping

2. **File Parsing**
   - Format detection (.txt, .pdf, .docx)
   - Case-insensitive lookup
   - Empty file handling

3. **API Endpoints**
   - Header parsing (`X-Show-Influential-Parts`, `X-Time-Limit`)
   - Authentication requirement
   - Request validation
   - Streaming response setup

### ✅ Frontend Coverage

1. **FileUpload Component**
   - File selection via button and drag-drop
   - File list display with size/time
   - Processing modal trigger
   - Result modal display with markdown rendering
   - Error notifications

2. **ProcessingModal Component**
   - Processing type selection (legal, styled, quick)
   - Conditional options display
   - Form submission with correct options
   - Loading state and disabled submit button

3. **Integration Flow**
   - File upload → processing → result streaming
   - Styled summary with style and influential parts flags
   - Quick summary with time limit
   - Error scenarios (network failure, server errors)
   - Multiple file uploads

---

## Mocking Strategy

### What We Mock (External Dependencies)
- **HuggingFace InferenceClient** — Avoid API quota, rate limits, costs
- **Network Requests (fetch)** — No backend needed, reproducible responses
- **localStorage** — Avoid browser storage pollution
- **Callbacks** — Test component integration in isolation

### What We Don't Mock (Internal Logic)
- **File Parsing** — Test real parsing logic
- **Prompt Construction** — Test actual prompt building
- **Component Rendering** — Test real React behavior
- **State Management** — Test real state updates

---

## Running Specific Tests

### Backend
```bash
# All tests
pytest

# Only AI tests
pytest tests/test_ai_interfaces_unit.py -v

# Styled summary tests
pytest tests/test_ai_interfaces_unit.py::TestStylizedSummary -v

# With coverage report
pytest --cov=. --cov-report=html
```

### Frontend
```bash
# All tests
npm run test

# Watch mode (auto-rerun on changes)
npm run test -- --watch

# Specific test file
npm run test -- FileUpload.test.tsx

# UI mode (visual test runner)
npm run test:ui

# Coverage report
npm run test:coverage
```

---

## Test Data

### Sample Text Chunks (Backend)
```python
sample_text_chunks = [
    "Первый фрагмент текста. Содержит важную информацию о компании.",
    "Второй фрагмент текста. Описывает процессы и процедуры.",
    "Третий фрагмент текста. Заключение и рекомендации."
]
```

### Mock Responses (Frontend)
- Streaming response with multiple chunks
- Error response (400, 500 status codes)
- Full text response (fallback when streaming unavailable)

---

## CI/CD Integration Example

### GitHub Actions Workflow
```yaml
name: Tests

on: [push, pull_request]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.11
      - run: |
          cd back-end
          pip install -r requirements-test.txt
          pytest --cov=. --cov-report=xml
      - uses: codecov/codecov-action@v2

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-node@v2
        with:
          node-version: 18
      - run: |
          cd front-end
          npm install
          npm run test -- --coverage
      - uses: codecov/codecov-action@v2
```

---

## Adding New Tests

1. **For backend**: Add test function to `tests/test_*.py` with `def test_*` prefix
2. **For frontend**: Add test case to `tests/*.test.tsx` with `it('should...')`
3. Both use standard arrange-act-assert pattern
4. Mock external dependencies, test internal logic
5. Keep tests isolated and fast

See `TESTING.md` for detailed templates and best practices.
