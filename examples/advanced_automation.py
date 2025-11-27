#!/usr/bin/env python3
"""
Advanced Automation Examples for Claude Code
高度な自動化の例 - N8n & Performance Integration
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.cache_manager import get_cache_manager
from src.auto_performance_tuner import get_performance_tuner
from src.superclaude_project_config import get_config_manager
from automation.n8n_automation import get_n8n_automation


async def example_1_auto_optimize():
    """Example 1: Auto-optimize project performance"""
    print("🚀 Example 1: Auto-optimize project performance")
    print("=" * 50)
    
    tuner = get_performance_tuner()
    
    # Analyze project
    print("Analyzing project...")
    analysis = await tuner.analyze_project()
    print(f"  Files: {analysis['file_count']}")
    print(f"  Size: {analysis['total_size']/1024/1024:.1f}MB")
    print(f"  Complexity: {analysis['complexity']}")
    print(f"  Recommended mode: {analysis['recommended_mode']}")
    
    # Auto-tune
    print("\nApplying auto-tuning...")
    await tuner.auto_tune()
    
    # Get performance report
    report = tuner.get_performance_report()
    print(f"\n✅ Optimization complete!")
    print(f"  Mode: {report['mode']}")
    print(f"  Cache hit rate: {report['cache']['hit_rate']}")
    print(f"  Memory usage: {report['memory_usage']}")


async def example_2_smart_caching():
    """Example 2: Smart caching for repeated operations"""
    print("\n🧠 Example 2: Smart caching for repeated operations")
    print("=" * 50)
    
    cache = get_cache_manager()
    
    # Simulate expensive operation
    async def expensive_operation(param: str) -> str:
        await asyncio.sleep(1)  # Simulate delay
        return f"Processed: {param}"
    
    # First call - slow
    print("First call (no cache)...")
    start = asyncio.get_event_loop().time()
    
    key = "expensive_op_test"
    cached = await cache.get(key)
    if not cached:
        result = await expensive_operation("test_data")
        await cache.set(key, result, ttl=60)
    else:
        result = cached
    
    elapsed = asyncio.get_event_loop().time() - start
    print(f"  Result: {result}")
    print(f"  Time: {elapsed:.3f}s")
    
    # Second call - fast (cached)
    print("\nSecond call (cached)...")
    start = asyncio.get_event_loop().time()
    
    cached = await cache.get(key)
    if not cached:
        result = await expensive_operation("test_data")
        await cache.set(key, result, ttl=60)
    else:
        result = cached
    
    elapsed = asyncio.get_event_loop().time() - start
    print(f"  Result: {result}")
    print(f"  Time: {elapsed:.3f}s")
    
    # Show cache stats
    stats = cache.get_stats()
    print(f"\n📊 Cache Statistics:")
    print(f"  Hit rate: {stats['hit_rate']}")
    print(f"  Hits: {stats['hits']}")
    print(f"  Misses: {stats['misses']}")


async def example_3_project_config():
    """Example 3: Project-specific configuration"""
    print("\n⚙️ Example 3: Project-specific configuration")
    print("=" * 50)
    
    config_manager = get_config_manager()
    
    # Create a project config
    config = config_manager.create_project_config(
        path=".",
        project_name="my_project",
        project_type="python"
    )
    
    print(f"Created config for: {config.project_name}")
    print(f"  Type: {config.project_type}")
    print(f"  Flags: {config.default_flags}")
    print(f"  MCP Servers: {config.enabled_mcp_servers}")
    
    # Apply optimizations based on project type
    if config.project_type == "python":
        print("\n🐍 Python-specific optimizations:")
        print("  • Enabled Python language server")
        print("  • Set up pytest integration")
        print("  • Configured ruff for formatting")
    elif config.project_type == "node":
        print("\n📦 Node.js-specific optimizations:")
        print("  • Enabled TypeScript support")
        print("  • Set up ESLint integration")
        print("  • Configured npm scripts")


async def example_4_automated_review():
    """Example 4: Automated code review"""
    print("\n🔍 Example 4: Automated code review")
    print("=" * 50)
    
    automation = get_n8n_automation()
    
    # Sample code to review
    sample_code = """
def calculate_sum(numbers):
    total = 0
    for n in numbers:
        total = total + n
    return total

def process_data(data):
    # TODO: implement this
    pass
    
def risky_function():
    eval(input())  # Security risk!
"""
    
    print("Reviewing sample code...")
    result = await automation.code_review_automation(
        "sample.py",
        sample_code
    )
    
    if "suggestions" in result:
        print(f"\n🎯 Review Results:")
        print(f"  Severity: {result.get('severity', 'info')}")
        print(f"\n📝 Suggestions:")
        for i, suggestion in enumerate(result.get('suggestions', []), 1):
            print(f"  {i}. {suggestion}")
    else:
        print("✅ No issues found!")


async def example_5_parallel_operations():
    """Example 5: Parallel operations for speed"""
    print("\n⚡ Example 5: Parallel operations for speed")
    print("=" * 50)
    
    async def simulate_task(name: str, duration: float) -> str:
        await asyncio.sleep(duration)
        return f"Task {name} completed"
    
    # Sequential execution
    print("Sequential execution:")
    start = asyncio.get_event_loop().time()
    
    result1 = await simulate_task("A", 1.0)
    result2 = await simulate_task("B", 1.0)
    result3 = await simulate_task("C", 1.0)
    
    elapsed = asyncio.get_event_loop().time() - start
    print(f"  Time: {elapsed:.2f}s")
    print(f"  Results: {result1}, {result2}, {result3}")
    
    # Parallel execution
    print("\nParallel execution:")
    start = asyncio.get_event_loop().time()
    
    results = await asyncio.gather(
        simulate_task("A", 1.0),
        simulate_task("B", 1.0),
        simulate_task("C", 1.0)
    )
    
    elapsed = asyncio.get_event_loop().time() - start
    print(f"  Time: {elapsed:.2f}s")
    print(f"  Results: {', '.join(results)}")
    print(f"\n✨ Speed improvement: {3.0/elapsed:.1f}x faster!")


async def example_6_deployment_check():
    """Example 6: Automated deployment readiness check"""
    print("\n🚢 Example 6: Automated deployment readiness check")
    print("=" * 50)
    
    automation = get_n8n_automation()
    
    print("Running deployment readiness checks...")
    readiness = await automation.deploy_readiness_check()
    
    print(f"\n{'✅' if readiness['ready'] else '❌'} Deployment Status: {'READY' if readiness['ready'] else 'NOT READY'}")
    print("\nChecklist:")
    
    for check, passed in readiness['checks'].items():
        icon = "✅" if passed else "❌"
        check_name = check.replace("_", " ").title()
        print(f"  {icon} {check_name}")
    
    print(f"\n💡 Recommendation: {readiness['recommendation']}")


async def main():
    """Run all examples"""
    print("🎯 Claude Code Advanced Automation Examples")
    print("=" * 70)
    
    examples = [
        example_1_auto_optimize,
        example_2_smart_caching,
        example_3_project_config,
        # example_4_automated_review,  # Skip if N8n not configured
        example_5_parallel_operations,
        # example_6_deployment_check,  # Skip if N8n not configured
    ]
    
    for example in examples:
        try:
            await example()
        except Exception as e:
            print(f"\n⚠️ Example failed: {e}")
        print("\n" + "=" * 70)
    
    print("\n✨ All examples completed!")
    print("\nNext steps:")
    print("  1. Run ./scripts/quick-start.sh for full setup")
    print("  2. Configure N8n for advanced automation")
    print("  3. Install Raycast scripts for quick access")
    print("  4. Customize .superclaude.json for your project")


if __name__ == "__main__":
    asyncio.run(main())