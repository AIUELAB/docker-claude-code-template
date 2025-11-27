---
command: optimize
description: Optimize code for performance and efficiency
arguments: [target, metric]
---

# Optimize Command

Optimize code for better performance, memory usage, and efficiency.

## Usage

```bash
/optimize [target] [metric]
```

## Arguments

- `target`: File, function, or module to optimize
- `metric` (optional): Optimization focus (speed, memory, size, startup)

## Optimization Types

### Speed Optimization
- Algorithm improvements
- Caching strategies
- Parallel processing
- Async operations
- Database query optimization
- Loop optimizations

### Memory Optimization
- Memory leak fixes
- Data structure optimization
- Lazy loading
- Object pooling
- Garbage collection tuning
- Reference management

### Size Optimization
- Code minification
- Dead code elimination
- Dependency reduction
- Bundle splitting
- Tree shaking
- Compression

### Startup Optimization
- Lazy imports
- Precompilation
- Resource preloading
- Connection pooling
- Cache warming
- Module initialization

## Optimization Process

1. **Profile** - Measure current performance
2. **Identify** - Find bottlenecks
3. **Optimize** - Apply improvements
4. **Measure** - Verify improvements
5. **Document** - Record changes and gains

## Profiling Tools

- **cProfile** - CPU profiling
- **memory_profiler** - Memory usage
- **line_profiler** - Line-by-line timing
- **py-spy** - Sampling profiler
- **tracemalloc** - Memory allocation tracking

## Examples

```bash
/optimize src/api.py speed           # Speed up API endpoints
/optimize DataProcessor memory       # Reduce memory usage
/optimize app.py startup             # Faster startup time
/optimize src/ size                  # Reduce code size
```

## Optimization Techniques

### Algorithm Level
- Big-O improvements
- Better data structures
- Memoization
- Dynamic programming
- Index optimization

### Code Level
- List comprehensions
- Generator expressions
- Built-in functions
- Vectorization
- JIT compilation

### System Level
- Multiprocessing
- Threading
- Async/await
- Connection pooling
- Resource caching

## Performance Metrics

```yaml
Before:
  - Execution Time: 5.2s
  - Memory Usage: 512MB
  - CPU Usage: 85%

After:
  - Execution Time: 1.3s (-75%)
  - Memory Usage: 128MB (-75%)
  - CPU Usage: 45% (-47%)
```

## Best Practices

- Measure before optimizing
- Optimize bottlenecks first
- Keep code readable
- Document optimizations
- Test after changes
- Consider trade-offs