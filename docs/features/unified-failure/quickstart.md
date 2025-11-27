# UnifiedFailureDatabase Quick Start Guide

Quick reference for developers using the UnifiedFailureDatabase system.

## Installation

The UnifiedFailureDatabase is already integrated into the project. No additional installation required.

```python
from src.unified_systems import (
    get_database,
    create_kairos_adapter,
    create_rca_adapter,
    create_pdca_adapter,
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
)
```

## Basic Usage

### Direct Database Access

```python
from src.unified_systems import get_database, SourceSystem, FailureSeverity

# Get database instance
db = get_database()

# Record a failure
failure_id = db.record_failure(
    source_system=SourceSystem.KAIROS,
    failure_type="port_conflict",
    description="Port 8000 already in use",
    severity=FailureSeverity.HIGH,
    context={"port": 8000, "service": "serena"},
    tags=["port_issue", "recurring"]
)

# Retrieve a failure
entry = db.get_failure(failure_id)
print(f"Failure: {entry.description}")
print(f"Severity: {entry.severity.value}")

# Query failures
recent_failures = db.query_failures(
    severity=FailureSeverity.CRITICAL,
    limit=10
)
```

### Using Adapters (Recommended for Existing Code)

#### KAIROS Adapter

```python
from src.unified_systems import create_kairos_adapter, get_database

db = get_database()
adapter = create_kairos_adapter(db)

# Record using KAIROS format
failure_id = adapter.record_failure({
    "task_id": "task-001",
    "task_description": "Deploy application",
    "failure_type": "deployment_error",
    "error_details": "Port conflict detected",
    "context": {"complexity": "COMPLEX"},
    "resolved": False
})

# Query in KAIROS format
failures = adapter.query_failures(failure_type="deployment_error")
```

#### RCA-Kaizen Adapter

```python
from src.unified_systems import create_rca_adapter, get_database

db = get_database()
adapter = create_rca_adapter(db)

# Record startup issue
failure_id = adapter.record_startup_issue(
    issue_type="port_conflict",
    service_name="serena",
    description="Port 8000 already in use",
    severity="ERROR",
    resolution="Changed to port 8001"
)
```

#### PDCA Guardian Adapter

```python
from src.unified_systems import create_pdca_adapter, get_database

db = get_database()
adapter = create_pdca_adapter(db)

# Record rule violation
failure_id = adapter.record_rule_violation(
    rule_violated="RULE_103",
    pattern="no_tests_pattern",
    description="Code changes without tests",
    severity="high",
    context={"file": "src/main.py", "line": 42}
)
```

## Advanced Queries

### Filter by Multiple Criteria

```python
from datetime import datetime, timedelta

# Get critical failures from last 7 days
critical_recent = db.query_failures(
    severity=FailureSeverity.CRITICAL,
    start_time=datetime.now() - timedelta(days=7),
    end_time=datetime.now()
)

# Get port conflicts from specific source
port_conflicts = db.query_failures(
    source=SourceSystem.RCA_KAIZEN,
    failure_type="port_conflict"
)

# Get recurring issues
recurring = db.query_failures(
    tags=["recurring"],
    limit=20
)
```

### Link Related Failures

```python
# Link failures about the same issue from different systems
db.link_related_failures([
    "kairos-failure-id",
    "rca-failure-id",
    "pdca-failure-id"
])

# Retrieve linked failures
entry = db.get_failure("kairos-failure-id")
for linked_id in entry.linked_records:
    linked_entry = db.get_failure(linked_id)
    print(f"Related: {linked_entry.description}")
```

## Resolution Tracking

```python
from src.unified_systems import ResolutionStatus

# Update resolution status
db.update_resolution_status(
    failure_id,
    ResolutionStatus.INVESTIGATING,
    "Analyzing root cause"
)

# Mark as resolved
db.update_resolution_status(
    failure_id,
    ResolutionStatus.RESOLVED,
    "Fixed by updating port configuration"
)

# Query unresolved failures
unresolved = db.query_failures(
    resolution_status=ResolutionStatus.PENDING
)
```

## Statistics and Analytics

```python
# Get system-wide statistics
stats = db.get_statistics()

print(f"Total failures: {stats['total_failures']}")
print(f"By source: {stats['by_source']}")
print(f"By severity: {stats['by_severity']}")
print(f"Top failure types: {stats['top_failure_types']}")
```

## Data Maintenance

```python
# Clean up old resolved failures (90 days)
removed_count = db.cleanup_old_entries(days=90)
print(f"Removed {removed_count} old entries")
```

## Enumerations

### FailureSeverity

```python
FailureSeverity.INFO      # Informational
FailureSeverity.LOW       # Low impact
FailureSeverity.MEDIUM    # Medium impact (default)
FailureSeverity.HIGH      # High impact
FailureSeverity.CRITICAL  # Critical impact
```

### ResolutionStatus

```python
ResolutionStatus.PENDING        # Not yet addressed
ResolutionStatus.INVESTIGATING  # Under investigation
ResolutionStatus.RESOLVED       # Fixed
ResolutionStatus.IGNORED        # Intentionally ignored
ResolutionStatus.RECURRING      # Issue has recurred
```

### SourceSystem

```python
SourceSystem.KAIROS         # KAIROS system
SourceSystem.RCA_KAIZEN     # RCA-Kaizen system
SourceSystem.PDCA_GUARDIAN  # PDCA Guardian system
SourceSystem.UNIFIED_MCP    # Unified MCP Manager
SourceSystem.UNKNOWN        # Unknown source
```

## Migration from Legacy Systems

### From KAIROS

```python
# Old way (still works)
from src.kairos.learning_engine import LearningEngine
engine = LearningEngine(".")
# ... use engine ...

# New way (recommended for new code)
from src.unified_systems import create_kairos_adapter, get_database
db = get_database()
adapter = create_kairos_adapter(db)
# ... use adapter ...

# Both write to the same unified database!
```

### From RCA-Kaizen

```python
# Old way (still works)
from src.rca_kaizen.startup_issue_tracker import get_tracker
tracker = get_tracker()
# ... use tracker ...

# New way (recommended for new code)
from src.unified_systems import create_rca_adapter, get_database
db = get_database()
adapter = create_rca_adapter(db)
# ... use adapter ...
```

### From PDCA Guardian

```python
# Old way (still works)
from src.pdca_guardian import PDCAGuardian
guardian = PDCAGuardian()
# ... use guardian ...

# New way (recommended for new code)
from src.unified_systems import create_pdca_adapter, get_database
db = get_database()
adapter = create_pdca_adapter(db)
# ... use adapter ...
```

## Best Practices

### 1. Use Adapters for Existing Code

If you have existing code using KAIROS, RCA-Kaizen, or PDCA Guardian formats, use the appropriate adapter instead of direct database access. This ensures format compatibility.

### 2. Use Direct Database for New Code

For new features, use the UnifiedFailureDatabase directly for cleaner code and full feature access.

### 3. Tag Failures Appropriately

Tags make searching easier. Use consistent naming:
- `service:serena` - Service-specific
- `recurring` - Known recurring issue
- `port_issue` - Category
- `critical_path` - Business impact

### 4. Link Related Failures

When the same root cause affects multiple systems, link the failures together for better analysis.

### 5. Update Resolution Status

Keep resolution status current for accurate system health monitoring.

### 6. Regular Cleanup

Run `cleanup_old_entries()` periodically to manage database size.

## Troubleshooting

### Database Not Found

```python
# Ensure you're using get_database() not direct instantiation
from src.unified_systems import get_database
db = get_database()  # ✅ Correct

# NOT this:
from src.unified_systems import UnifiedFailureDatabase
db = UnifiedFailureDatabase()  # ❌ Creates separate instance
```

### Format Conversion Issues

```python
# If adapter conversion fails, check your data format
try:
    adapter.record_failure(legacy_data)
except Exception as e:
    print(f"Conversion error: {e}")
    print(f"Data: {legacy_data}")
```

### Query Returns No Results

```python
# Check if you're querying the right source
all_failures = db.query_failures()  # All sources
kairos_only = db.query_failures(source=SourceSystem.KAIROS)

# Check severity filter
high_and_critical = db.query_failures(
    severity=FailureSeverity.HIGH  # Only HIGH, not CRITICAL
)
```

## Support

For issues or questions:
1. Check test files: `tests/unit/test_unified_failure_database.py`
2. Read completion report: `claudedocs/PHASE1_WEEK1_COMPLETION_REPORT.md`
3. See source code: `src/unified_systems/failure_database.py`

## Related Documentation

- [Phase 1 Week 1 Completion Report](../claudedocs/PHASE1_WEEK1_COMPLETION_REPORT.md)
- [System Integration Manager](../src/kairos/system_integrations.py)
- [Test Suite](../tests/unit/test_unified_failure_database.py)
