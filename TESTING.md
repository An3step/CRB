# Testing Guide

This document describes the testing strategy and how to run tests for the ContentCLR project.

## Backend Tests (Python)

### Structure
- `back-end/tests/conftest.py` — Shared fixtures and configuration
- `back-end/tests/test_ai_interfaces_unit.py` — Unit tests for AI modules (styled_summary, timelimit_conditional_length)
- `back-end/tests/test_file_parser_unit.py` — Unit tests for file parsing
- `back-end/tests/test_main_integration.py` — Integration tests for FastAPI endpoints

### Running Tests

#### Install dependencies
```bash
cd back-end
pip install pytest pytest-cov
```

#### Run all tests
```bash
pytest
```

#### Run specific test file
```bash
pytest tests/test_ai_interfaces_unit.py -v
```

#### Run with coverage report
```bash
pytest --cov=. --cov-report=html
```

#### Run only unit tests (marked as @pytest.mark.unit)
```bash
pytest -m unit
```

### Test Categories

#### Unit Tests
- **AI Interfaces Unit** (`test_ai_interfaces_unit.py`)
  - Mocks: `huggingface_hub.InferenceClient`, `chunk_optimizer`
  - Tests: prompt construction, streaming behavior, bold highlighting flag
  - No external API calls

- **File Parser Unit** (`test_file_parser_unit.py`)
  - Mocks: None (isolated functions)
  - Tests: file format detection, parsing logic
  - No file system I/O (uses BytesIO)

#### Integration Tests
- **Main API Integration** (`test_main_integration.py`)
  - Mocks: `huggingface_hub.InferenceClient` (external API), DAO layers (with fallback)
  - Tests: HTTP request/response, header parsing, streaming response
  - Uses `TestClient` from FastAPI

### Key Mocking Strategy

1. **Always Mock**:
   - `huggingface_hub.InferenceClient` — External AI API (slow, requires token, limited quota)
   - Network calls to external services
   
2. **Never Mock (when possible)**:
   - Internal file parsing functions
   - DAO layers (unless testing error scenarios)
   - Chunk optimization logic

3. **Conditional Mocks**:
   - DAO classes in integration tests — use real in-memory DBs or SQLite for isolated testing

---

## Frontend Tests (TypeScript/React)

### Structure
- `front-end/tests/FileUpload.test.tsx` — Unit tests for FileUpload component
- `front-end/tests/ProcessingModal.test.tsx` — Unit tests for ProcessingModal component
- `front-end/tests/FileUpload.integration.test.tsx` — Integration tests for upload flow

### Running Tests

#### Install dependencies
```bash
cd front-end
npm install --save-dev vitest @testing-library/react @testing-library/user-event
```

#### Run all tests
```bash
npm run test
```

#### Run tests in watch mode
```bash
npm run test -- --watch
```

#### Run with coverage
```bash
npm run test -- --coverage
```

#### Run specific test file
```bash
npm run test -- FileUpload.test.tsx
```

### Test Categories

#### Unit Tests

- **FileUpload Component** (`FileUpload.test.tsx`)
  - Mocks: `fetch`, `localStorage`
  - Tests: file selection, drag-and-drop, modal display, markdown rendering
  - No real API calls

- **ProcessingModal Component** (`ProcessingModal.test.tsx`)
  - Mocks: callback functions (`onClose`, `onSubmit`)
  - Tests: option selection, form submission, loading state
  - No API calls

#### Integration Tests

- **FileUpload Flow** (`FileUpload.integration.test.tsx`)
  - Mocks: `fetch` (response body as stream)
  - Tests: complete upload → process → result flow
  - Tests: styled summary with influential parts flag
  - Tests: quick summary with time limit
  - Tests: error handling

### Key Mocking Strategy

1. **Always Mock**:
   - `fetch()` — Network requests to backend
   - `localStorage` — For auth token
   - Callback props in child components (unit tests only)

2. **Never Mock (in integration tests)**:
   - React component rendering
   - User interactions (click, input, etc.)
   - Internal state management

3. **Conditional**:
   - Child components (mock in parent unit tests, don't mock in integration tests)

---

## Mock Examples

### Backend: Mocking HuggingFace Client
```python
@patch('ai_interfaces.styled_summary.client')
def test_stylistic_summary(mock_client):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "Mocked result"
    mock_client.chat_completion.return_value = mock_response
    
    result = stylistic_summary(chunks, bold_key_fragments=True)
    assert "result" in result
```

### Frontend: Mocking Fetch
```typescript
global.fetch = vi.fn(() =>
  Promise.resolve({
    ok: true,
    body: {
      getReader: () => ({
        read: vi.fn()
          .mockResolvedValueOnce({ value: new TextEncoder().encode('Part 1'), done: false })
          .mockResolvedValueOnce({ value: undefined, done: true }),
      }),
    },
    headers: new Headers(),
  })
);
```

---

## Test Coverage Goals

| Component | Unit | Integration | Coverage |
|-----------|------|-------------|----------|
| AI Interfaces | ✅ | ❌ | 80%+ |
| File Parser | ✅ | ❌ | 85%+ |
| API Endpoints | ❌ | ✅ | 75%+ |
| FileUpload | ✅ | ✅ | 80%+ |
| ProcessingModal | ✅ | ❌ | 85%+ |

---

## CI/CD Integration

Add to your CI pipeline:

### GitHub Actions (Python)
```yaml
- name: Run backend tests
  run: |
    cd back-end
    pip install pytest pytest-cov
    pytest --cov --cov-report=xml
```

### GitHub Actions (TypeScript)
```yaml
- name: Run frontend tests
  run: |
    cd front-end
    npm install
    npm run test -- --coverage
```

---

## Troubleshooting

### Backend Tests Fail with Import Error
```
ModuleNotFoundError: No module named 'main'
```
**Solution**: Tests use `sys.path.insert(0, str(backend_dir))` in conftest.py. Ensure Python path is correct.

### Frontend Tests Timeout
**Solution**: Increase timeout in `vitest.config.ts`:
```typescript
test: {
  testTimeout: 10000, // 10 seconds
}
```

### Fetch Mock Not Working
**Solution**: Ensure `global.fetch` is mocked before importing components:
```typescript
global.fetch = vi.fn();
```

---

## Best Practices

1. **Test Names**: Use descriptive names — `test_stream_stylistic_summary_with_bold_flag`
2. **Arrange-Act-Assert**: Clear three-phase tests
3. **One Assertion Per Test**: Better isolation and debugging
4. **Mock External Services**: Never rely on actual APIs in tests
5. **Test User Behavior**: Not implementation details
6. **Keep Tests Fast**: Use in-memory databases, avoid sleeps

---

## Adding New Tests

### Template: Unit Test (Python)
```python
@patch('module.external_dependency')
def test_feature(mock_dep):
    mock_dep.return_value = "mocked"
    
    result = function_under_test()
    
    assert result == expected_value
    mock_dep.assert_called_once()
```

### Template: Integration Test (TypeScript)
```typescript
it('should complete full flow', async () => {
  const user = userEvent.setup();
  
  // Setup
  global.fetch = vi.fn(() => Promise.resolve({ ... }));
  
  // Act
  render(<ComponentUnderTest />);
  await user.click(screen.getByRole('button'));
  
  // Assert
  await waitFor(() => {
    expect(screen.getByText('expected text')).toBeInTheDocument();
  });
});
```
