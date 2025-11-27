"""
Selective Approval System
=========================

Intelligent approval system that selectively requires user confirmation
based on operation risk, context, and historical patterns.

Features:
1. Risk-based approval thresholds
2. Context-aware decision making
3. Learning from user decisions
4. Customizable approval rules
5. Batch approval for similar operations
"""

import hashlib
import json
import os
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path


class ApprovalDecision(Enum):
    """User approval decisions"""

    APPROVE = "approve"
    DENY = "deny"
    APPROVE_ALL = "approve_all"  # Approve all similar
    DENY_ALL = "deny_all"  # Deny all similar
    SKIP = "skip"  # Defer decision


@dataclass
class ApprovalRequest:
    """Approval request structure"""

    operation: str
    risk_level: int
    category: str
    context: dict
    timestamp: str
    request_id: str
    similar_operations: list[str] = None
    auto_approve_timeout: int = 30  # seconds

    def __post_init__(self):
        if not self.request_id:
            self.request_id = self._generate_id()
        if self.similar_operations is None:
            self.similar_operations = []

    def _generate_id(self) -> str:
        """Generate unique request ID"""
        data = f"{self.operation}{self.timestamp}{os.urandom(8).hex()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]


class SelectiveApproval:
    """
    Intelligent selective approval system with learning capabilities.
    """

    def __init__(self, config_path: str | None = None, interactive: bool = True) -> None:
        self.config_path = config_path or "approval_config.json"
        self.interactive = interactive
        self.config = self._load_config()

        # Approval history for learning
        self.approval_history = deque(maxlen=1000)
        self.pattern_cache = {}
        self.batch_decisions = {}

        # Pending approvals
        self.pending_approvals = {}
        self.approval_lock = threading.Lock()

        # Learning data
        self.user_patterns = defaultdict(lambda: {"approved": 0, "denied": 0})
        self.time_patterns = defaultdict(list)
        self.context_patterns = defaultdict(list)

        # Auto-approval rules
        self.auto_approve_patterns = []
        self.auto_deny_patterns = []

        # Statistics
        self.stats = {
            "total_requests": 0,
            "auto_approved": 0,
            "auto_denied": 0,
            "user_approved": 0,
            "user_denied": 0,
            "timeouts": 0,
        }

        # Load historical data
        self._load_history()

    def _load_config(self) -> dict:
        """Load approval configuration"""
        config_file = Path(self.config_path)

        default_config = {
            "approval_threshold": 7,  # Risk level requiring approval
            "auto_approve_threshold": 3,  # Auto-approve below this
            "auto_deny_threshold": 9,  # Auto-deny above this
            "batch_similarity_threshold": 0.8,  # Similarity for batching
            "learning_enabled": True,
            "max_pending_approvals": 10,
            "default_timeout": 30,  # seconds
            "ui_type": "terminal",  # terminal, dialog, web
            "notification_enabled": True,
        }

        if config_file.exists():
            try:
                with config_file.open() as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except Exception as e:
                print(f"⚠️ Failed to load approval config: {e}")

        return default_config

    def _load_history(self) -> None:
        """Load historical approval data"""
        history_file = Path("approval_history.json")

        if history_file.exists():
            try:
                with history_file.open() as f:
                    data = json.load(f)

                    # Load approval history
                    for item in data.get("history", []):
                        self.approval_history.append(item)

                    # Load user patterns
                    self.user_patterns.update(data.get("patterns", {}))

                    # Load auto-approval rules
                    self.auto_approve_patterns = data.get("auto_approve", [])
                    self.auto_deny_patterns = data.get("auto_deny", [])

            except Exception as e:
                print(f"⚠️ Failed to load approval history: {e}")

    def _save_history(self) -> None:
        """Save approval history for learning"""
        history_file = Path("approval_history.json")

        try:
            data = {
                "history": list(self.approval_history)[-100:],  # Keep last 100
                "patterns": dict(self.user_patterns),
                "auto_approve": self.auto_approve_patterns,
                "auto_deny": self.auto_deny_patterns,
                "statistics": self.stats,
            }

            with history_file.open("w") as f:
                json.dump(data, f, indent=2, default=str)

        except Exception as e:
            print(f"⚠️ Failed to save approval history: {e}")

    def requires_approval(
        self, operation: str, risk_level: int, category: str, context: dict
    ) -> tuple[bool, str]:
        """
        Determine if operation requires user approval.

        Returns:
            Tuple of (requires_approval, reason)
        """
        self.stats["total_requests"] += 1

        # Check auto-deny patterns
        for pattern in self.auto_deny_patterns:
            if self._matches_pattern(operation, pattern):
                self.stats["auto_denied"] += 1
                return False, f"Auto-denied: matches pattern {pattern}"

        # Check auto-approve patterns
        for pattern in self.auto_approve_patterns:
            if self._matches_pattern(operation, pattern):
                self.stats["auto_approved"] += 1
                return False, "Auto-approved: matches trusted pattern"

        # Risk-based decision
        if risk_level <= self.config["auto_approve_threshold"]:
            self.stats["auto_approved"] += 1
            return False, f"Auto-approved: low risk ({risk_level})"

        if risk_level >= self.config["auto_deny_threshold"]:
            # Very high risk - always require approval or deny
            if risk_level >= 10:
                self.stats["auto_denied"] += 1
                return False, f"Auto-denied: critical risk ({risk_level})"
            return True, f"Approval required: high risk ({risk_level})"

        # Check if we've seen similar operations
        if self.config["learning_enabled"]:
            decision = self._check_learned_patterns(operation, category, context)
            if decision:
                return decision

        # Default: require approval for medium-high risk
        if risk_level >= self.config["approval_threshold"]:
            return True, f"Approval required: risk level {risk_level}"

        self.stats["auto_approved"] += 1
        return False, f"Auto-approved: acceptable risk ({risk_level})"

    def _matches_pattern(self, operation: str, pattern: str) -> bool:
        """Check if operation matches a pattern"""
        import re

        try:
            # Simple wildcard matching
            if "*" in pattern:
                regex = pattern.replace("*", ".*")
                return bool(re.match(regex, operation, re.IGNORECASE))

            # Exact match
            return operation.lower() == pattern.lower()

        except (re.error, AttributeError, ValueError) as e:
            print(f"⚠️ Pattern matching error for '{pattern}': {type(e).__name__}: {e!s}")
            return False

    def _check_learned_patterns(
        self, operation: str, category: str, context: dict
    ) -> tuple[bool, str] | None:
        """Check learned patterns from user history"""
        # Create pattern key
        pattern_key = self._create_pattern_key(operation, category)

        if pattern_key in self.user_patterns:
            pattern_data = self.user_patterns[pattern_key]
            approved = pattern_data["approved"]
            denied = pattern_data["denied"]

            # Strong approval pattern
            if approved > 5 and denied == 0:
                self.stats["auto_approved"] += 1
                return False, "Auto-approved: consistently approved pattern"

            # Strong denial pattern
            if denied > 3 and approved == 0:
                self.stats["auto_denied"] += 1
                return False, "Auto-denied: consistently denied pattern"

            # Mixed pattern - require approval
            if approved > 0 and denied > 0:
                return (
                    True,
                    f"Approval required: mixed history ({approved} approved, {denied} denied)",
                )

        return None

    def _create_pattern_key(self, operation: str, category: str) -> str:
        """Create a pattern key for learning"""
        # Simplify operation for pattern matching
        import re

        # Remove specific paths/values, keep structure
        simplified = re.sub(r"/[^/\s]+", "/PATH", operation)
        simplified = re.sub(r"[0-9]+", "NUM", simplified)
        simplified = re.sub(r'"[^"]*"', '"VALUE"', simplified)
        simplified = re.sub(r"'[^']*'", "'VALUE'", simplified)

        return f"{category}:{simplified[:100]}"

    def request_approval(
        self,
        operation: str,
        risk_level: int,
        category: str,
        context: dict,
        timeout: int | None = None,
    ) -> ApprovalDecision:
        """
        Request user approval for an operation.

        Returns:
            ApprovalDecision enum value
        """
        # Create approval request
        request = ApprovalRequest(
            operation=operation,
            risk_level=risk_level,
            category=category,
            context=context,
            timestamp=datetime.now().isoformat(),
            request_id=None,
            auto_approve_timeout=timeout or self.config["default_timeout"],
        )

        # Find similar pending operations for batch approval
        similar = self._find_similar_operations(request)
        if similar:
            request.similar_operations = similar

        # Store pending request
        with self.approval_lock:
            self.pending_approvals[request.request_id] = request

            # Check pending limit
            if len(self.pending_approvals) > self.config["max_pending_approvals"]:
                # Remove oldest
                oldest = min(self.pending_approvals.values(), key=lambda r: r.timestamp)
                del self.pending_approvals[oldest.request_id]

        # Get user decision
        if self.interactive:
            decision = self._get_user_decision(request)
        else:
            # Non-interactive mode - timeout or deny
            decision = self._wait_for_decision(request)

        # Record decision for learning
        self._record_decision(request, decision)

        # Clean up
        with self.approval_lock:
            self.pending_approvals.pop(request.request_id, None)

        return decision

    def _find_similar_operations(self, request: ApprovalRequest) -> list[str]:
        """Find similar pending operations for batch approval"""
        similar = []

        with self.approval_lock:
            for _req_id, req in self.pending_approvals.items():
                if req.category == request.category:
                    similarity = self._calculate_similarity(request.operation, req.operation)

                    if similarity >= self.config["batch_similarity_threshold"]:
                        similar.append(req.operation[:50])

        return similar[:5]  # Limit to 5 similar operations

    def _calculate_similarity(self, op1: str, op2: str) -> float:
        """Calculate similarity between two operations"""
        # Simple token-based similarity
        tokens1 = set(op1.lower().split())
        tokens2 = set(op2.lower().split())

        if not tokens1 or not tokens2:
            return 0.0

        intersection = tokens1 & tokens2
        union = tokens1 | tokens2

        return len(intersection) / len(union)

    def _get_user_decision(self, request: ApprovalRequest) -> ApprovalDecision:
        """Get user decision through interactive UI"""
        # Display approval request
        print("\n" + "=" * 60)
        print("🔐 APPROVAL REQUIRED")
        print("=" * 60)
        print(f"Operation: {request.operation[:100]}")
        print(f"Risk Level: {request.risk_level}/10")
        print(f"Category: {request.category}")

        if request.similar_operations:
            print(f"\n📋 Similar operations pending ({len(request.similar_operations)}):")
            for op in request.similar_operations:
                print(f"  • {op}")

        print("\n" + "Options:")
        print("  [a] Approve")
        print("  [d] Deny")

        if request.similar_operations:
            print("  [A] Approve ALL similar")
            print("  [D] Deny ALL similar")

        print("  [s] Skip (timeout)")
        print(f"\nAuto-timeout in {request.auto_approve_timeout} seconds...")

        # Get user input with timeout
        import select
        import sys

        if sys.platform == "win32":
            # Windows doesn't support select on stdin
            import msvcrt

            start_time = time.time()
            while time.time() - start_time < request.auto_approve_timeout:
                if msvcrt.kbhit():
                    choice = msvcrt.getch().decode("utf-8").lower()
                    return self._parse_decision(choice)
                time.sleep(0.1)
        else:
            # Unix-like systems
            ready, _, _ = select.select([sys.stdin], [], [], request.auto_approve_timeout)

            if ready:
                choice = sys.stdin.readline().strip().lower()
                return self._parse_decision(choice)

        # Timeout
        print("\n⏱️ Approval timeout - operation denied")
        self.stats["timeouts"] += 1
        return ApprovalDecision.DENY

    def _parse_decision(self, choice: str) -> ApprovalDecision:
        """Parse user input to decision"""
        if choice == "a":
            return ApprovalDecision.APPROVE
        elif choice == "d":
            return ApprovalDecision.DENY
        elif choice == "A":
            return ApprovalDecision.APPROVE_ALL
        elif choice == "D":
            return ApprovalDecision.DENY_ALL
        elif choice == "s":
            return ApprovalDecision.SKIP
        else:
            return ApprovalDecision.DENY

    def _wait_for_decision(self, request: ApprovalRequest) -> ApprovalDecision:
        """Wait for external decision (non-interactive mode)"""
        # Check if decision was already made
        if request.request_id in self.batch_decisions:
            return self.batch_decisions[request.request_id]

        # Wait for timeout
        time.sleep(request.auto_approve_timeout)

        # Check again after timeout
        if request.request_id in self.batch_decisions:
            return self.batch_decisions[request.request_id]

        # Default to deny after timeout
        self.stats["timeouts"] += 1
        return ApprovalDecision.DENY

    def _record_decision(self, request: ApprovalRequest, decision: ApprovalDecision) -> None:
        """Record user decision for learning"""
        # Update statistics
        self._update_decision_stats(decision)

        # Record in history
        self._add_to_history(request, decision)

        # Update patterns
        self._update_user_patterns(request, decision)

        # Handle batch decisions
        self._apply_batch_decision(request, decision)

    def _update_decision_stats(self, decision: ApprovalDecision) -> None:
        """Update decision statistics."""
        if decision in [ApprovalDecision.APPROVE, ApprovalDecision.APPROVE_ALL]:
            self.stats["user_approved"] += 1
        elif decision in [ApprovalDecision.DENY, ApprovalDecision.DENY_ALL]:
            self.stats["user_denied"] += 1

    def _add_to_history(self, request: ApprovalRequest, decision: ApprovalDecision) -> None:
        """Add decision to history."""
        history_entry = {
            "operation": request.operation,
            "category": request.category,
            "risk_level": request.risk_level,
            "decision": decision.value,
            "timestamp": request.timestamp,
        }
        self.approval_history.append(history_entry)

    def _update_user_patterns(self, request: ApprovalRequest, decision: ApprovalDecision) -> None:
        """Update user decision patterns."""
        pattern_key = self._create_pattern_key(request.operation, request.category)

        if decision in [ApprovalDecision.APPROVE, ApprovalDecision.APPROVE_ALL]:
            self._update_approve_pattern(pattern_key)
        elif decision in [ApprovalDecision.DENY, ApprovalDecision.DENY_ALL]:
            self._update_deny_pattern(pattern_key)

    def _update_approve_pattern(self, pattern_key: str) -> None:
        """Update approval pattern and auto-approve list."""
        self.user_patterns[pattern_key]["approved"] += 1

        # Add to auto-approve if consistent
        if self.user_patterns[pattern_key]["approved"] >= 10:
            if pattern_key not in self.auto_approve_patterns:
                self.auto_approve_patterns.append(pattern_key)
                print(f"✅ Added to auto-approve patterns: {pattern_key[:50]}")

    def _update_deny_pattern(self, pattern_key: str) -> None:
        """Update deny pattern and auto-deny list."""
        self.user_patterns[pattern_key]["denied"] += 1

        # Add to auto-deny if consistent
        if self.user_patterns[pattern_key]["denied"] >= 5:
            if pattern_key not in self.auto_deny_patterns:
                self.auto_deny_patterns.append(pattern_key)
                print(f"⛔ Added to auto-deny patterns: {pattern_key[:50]}")

    def _apply_batch_decision(self, request: ApprovalRequest, decision: ApprovalDecision) -> None:
        """Apply batch decision to pending approvals."""
        if decision == ApprovalDecision.APPROVE_ALL:
            self._apply_batch_approve(request.category)
        elif decision == ApprovalDecision.DENY_ALL:
            self._apply_batch_deny(request.category)

    def _apply_batch_approve(self, category: str) -> None:
        """Apply approve to all pending requests in category."""
        with self.approval_lock:
            for req_id, req in self.pending_approvals.items():
                if req.category == category:
                    self.batch_decisions[req_id] = ApprovalDecision.APPROVE

    def _apply_batch_deny(self, category: str) -> None:
        """Apply deny to all pending requests in category."""
        with self.approval_lock:
            for req_id, req in self.pending_approvals.items():
                if req.category == category:
                    self.batch_decisions[req_id] = ApprovalDecision.DENY

        # Save history periodically
        if len(self.approval_history) % 10 == 0:
            self._save_history()

    def set_approval_rule(self, pattern: str, decision: str) -> None:
        """Manually set an approval rule"""
        if decision == "approve":
            if pattern not in self.auto_approve_patterns:
                self.auto_approve_patterns.append(pattern)
                print(f"✅ Added auto-approve rule: {pattern}")
        elif decision == "deny":
            if pattern not in self.auto_deny_patterns:
                self.auto_deny_patterns.append(pattern)
                print(f"⛔ Added auto-deny rule: {pattern}")

        self._save_history()

    def get_statistics(self) -> dict:
        """Get approval statistics"""
        total = self.stats["total_requests"]

        if total == 0:
            return self.stats

        return {
            **self.stats,
            "auto_approve_rate": f"{(self.stats['auto_approved'] / total * 100):.1f}%",
            "auto_deny_rate": f"{(self.stats['auto_denied'] / total * 100):.1f}%",
            "user_approval_rate": f"{(self.stats['user_approved'] / total * 100):.1f}%",
            "timeout_rate": f"{(self.stats['timeouts'] / total * 100):.1f}%",
            "learned_patterns": len(self.user_patterns),
            "auto_rules": {
                "approve": len(self.auto_approve_patterns),
                "deny": len(self.auto_deny_patterns),
            },
        }

    def reset_learning(self) -> None:
        """Reset learned patterns"""
        self.user_patterns.clear()
        self.auto_approve_patterns.clear()
        self.auto_deny_patterns.clear()
        self.approval_history.clear()

        print("🔄 Learning data reset")
        self._save_history()


if __name__ == "__main__":
    # Test the selective approval system
    approval = SelectiveApproval(interactive=True)

    print("🔐 Selective Approval System Test")
    print("=" * 50)

    # Test operations with different risk levels
    test_cases = [
        ("ls -la", 1, "filesystem", {}),
        ("rm -rf /tmp/test", 5, "filesystem", {}),
        ("DROP TABLE users", 8, "database", {}),
        ("chmod 777 /etc", 9, "security", {}),
        ("git commit -m 'test'", 3, "git", {}),
    ]

    for operation, risk, category, context in test_cases:
        print(f"\n📝 Testing: {operation}")

        # Check if approval required
        needs_approval, reason = approval.requires_approval(operation, risk, category, context)

        print(f"  Approval needed: {needs_approval}")
        print(f"  Reason: {reason}")

        if needs_approval:
            # Request approval
            decision = approval.request_approval(operation, risk, category, context, timeout=10)
            print(f"  Decision: {decision.value}")

    # Show statistics
    print("\n📊 Statistics:")
    stats = approval.get_statistics()
    print(json.dumps(stats, indent=2))
