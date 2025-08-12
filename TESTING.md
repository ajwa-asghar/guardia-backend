# Backend Testing Checklist

## Automated Tests
- [ ] All unit tests pass (`pytest tests/`)
- [ ] Code coverage >80% (`pytest --cov=app`)
- [ ] No linting errors (`flake8`)
- [ ] No type errors (`mypy`)

## Manual Testing
1. Authentication:
   - [ ] Valid Firebase token works
   - [ ] Invalid token rejected
   - [ ] Token expiration handled

2. Audio Processing:
   - [ ] Audio upload works
   - [ ] Speech-to-text conversion successful
   - [ ] Threat detection working
   - [ ] Response time < 2 seconds

3. API Endpoints:
   - [ ] /api/health returns 200
   - [ ] /api/stream accepts audio
   - [ ] Error responses formatted correctly

4. Security:
   - [ ] Rate limiting working
   - [ ] CORS configured correctly
   - [ ] File size limits enforced

## Performance Testing
- [ ] Server handles 10 concurrent requests
- [ ] Memory usage stable
- [ ] No memory leaks after 1 hour operation