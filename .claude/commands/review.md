---
command: review
description: Perform comprehensive code review
arguments: [target, focus]
---

# Review Command

Perform thorough code review with actionable feedback.

## Usage

```bash
/review [target] [focus]
```

## Arguments

- `target`: File, PR, or directory to review
- `focus` (optional): Review focus area (security, performance, style, architecture)

## Review Areas

### Security Review
- SQL injection risks
- XSS vulnerabilities
- Authentication issues
- Input validation
- Secrets in code
- Dependency vulnerabilities

### Performance Review
- Algorithm complexity
- Database queries
- Memory leaks
- Caching opportunities
- Async/await usage
- Resource management

### Code Quality
- Readability
- Maintainability
- Test coverage
- Documentation
- Error handling
- Code duplication

### Architecture Review
- Design patterns
- SOLID principles
- Coupling/cohesion
- API design
- Module boundaries
- Scalability

## Review Process

1. **Static Analysis** - Automated checks
2. **Code Reading** - Manual inspection
3. **Test Review** - Coverage and quality
4. **Documentation** - Comments and docs
5. **Report** - Findings and recommendations

## Output Format

```markdown
## Code Review Report

### Summary
- Files Reviewed: X
- Issues Found: Y
- Security: A, Performance: B, Quality: C

### Critical Issues
1. [SECURITY] SQL injection in user_query()
2. [PERFORMANCE] N+1 query in get_users()

### Recommendations
1. Add input validation
2. Implement caching
3. Improve error handling

### Positive Findings
- Good test coverage
- Clean architecture
- Well documented
```

## Examples

```bash
/review src/api.py security          # Security-focused review
/review PR#123 performance          # Review pull request
/review src/ architecture           # Architecture review
/review .                           # Full project review
```

## Checklist Applied

- [ ] Security vulnerabilities
- [ ] Performance bottlenecks
- [ ] Code smells
- [ ] Test coverage
- [ ] Documentation
- [ ] Error handling
- [ ] Logging
- [ ] Type hints
- [ ] Best practices