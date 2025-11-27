---
command: test
description: Create comprehensive tests for code
arguments: [target, type]
---

# Test Command

Generate and run comprehensive tests for your code.

## Usage

```bash
/test [target] [type]
```

## Arguments

- `target`: File, function, or module to test
- `type` (optional): Test type (unit, integration, e2e, performance)

## Test Types

### Unit Tests
- Test individual functions/methods
- Mock external dependencies
- Fast execution
- High coverage

### Integration Tests
- Test component interactions
- Real dependencies
- Database/API testing
- End-to-end workflows

### Performance Tests
- Benchmark execution time
- Memory usage profiling
- Load testing
- Optimization validation

## Process

1. **Analyze** - Understand code behavior and edge cases
2. **Generate** - Create comprehensive test cases
3. **Execute** - Run tests with coverage
4. **Report** - Show results and coverage metrics
5. **Iterate** - Add missing test cases

## Examples

```bash
/test src/main.py unit              # Create unit tests for main.py
/test UserService integration       # Integration tests for UserService
/test api/ e2e                      # End-to-end tests for API
/test calculate_metrics performance # Performance test for function
```

## Test Generation Features

- **Edge Cases** - Boundary values, nulls, empties
- **Happy Path** - Normal operation scenarios
- **Error Cases** - Exception handling
- **Fixtures** - Reusable test data
- **Mocks** - External dependency simulation
- **Parametrization** - Multiple test inputs

## Coverage Goals

- Line Coverage: > 80%
- Branch Coverage: > 75%
- Function Coverage: 100%
- Critical Path: 100%

## Tools Used

- **pytest** - Test framework
- **pytest-cov** - Coverage reporting
- **pytest-mock** - Mocking support
- **pytest-benchmark** - Performance testing
- **hypothesis** - Property-based testing