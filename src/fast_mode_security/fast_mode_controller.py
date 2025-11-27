"""
Fast Mode Controller
====================

Central controller that integrates all security components for safe fast mode operation.
Orchestrates environment detection, operation blocking, and audit logging.

This is the main entry point for the fast mode security system.
"""

import asyncio
import concurrent.futures
import json
import os
import subprocess
import sys
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from .audit_logger import AuditLogger, LogLevel
from .environment_detector import EnvironmentDetector
from .operation_blocker import OperationBlocker
from .risk_scorer import RiskScorer

# Phase 1 components
from .selective_approval import SelectiveApproval
from .snapshot_manager import SnapshotManager

# Unified risk analyzer (simplified)
from .unified_risk_analyzer import UnifiedRiskAnalyzer


class FastModeStatus(Enum):
    """Fast mode operational status"""

    ENABLED = "enabled"
    DISABLED = "disabled"
    RESTRICTED = "restricted"  # Enabled with limitations
    EMERGENCY_STOP = "emergency_stop"  # Forcefully disabled


class FastModeController:
    """
    Master controller for fast mode security system.
    Coordinates all security components and makes final decisions.
    """

    def __init__(self, config_path: str | None = None):
        self.config_path = config_path or "fast_mode_config.json"
        self.config = self._load_config()

        # Phase 0: Basic components
        self.env_detector = EnvironmentDetector(config_path)
        self.op_blocker = OperationBlocker(config_path)
        self.audit_logger = AuditLogger(enable_alerts=self.config.get("enable_alerts", True))

        # Phase 1: Basic safety components
        self.selective_approval = SelectiveApproval()
        self.snapshot_manager = SnapshotManager()
        self.risk_scorer = RiskScorer()

        # Unified risk analyzer (simplified from Phase 2)
        self.risk_analyzer = UnifiedRiskAnalyzer()

        # Current status
        self.status = FastModeStatus.DISABLED
        self.environment = None
        self.risk_profile = {}

        # Statistics
        self.session_stats = {
            "operations_processed": 0,
            "operations_blocked": 0,
            "operations_warned": 0,
            "session_start": datetime.now().isoformat(),
            "emergency_stops": 0,
            "risk_analyses": 0,
        }

        # Initialize fast mode based on environment
        self._initialize_fast_mode()

        # Set up alert handlers
        self._setup_alert_handlers()

        # Start background tasks for Phase 2 components
        self._start_background_tasks()

    def _load_config(self) -> dict:
        """Load configuration from file."""
        config_file = Path(self.config_path)

        default_config = {
            "auto_enable": True,
            "enable_alerts": True,
            "max_risk_level": 5,
            "production_override": False,
            "timeout_minutes": 30,
            "require_confirmation_risk": 7,
            "emergency_stop_risk": 10,
            "allowed_environments": ["development", "local", "testing"],
            "restricted_environments": ["staging"],
            "blocked_environments": ["production"],
        }

        if config_file.exists():
            try:
                with config_file.open() as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except (json.JSONDecodeError, OSError) as e:
                print(f"⚠️ Failed to load config, using defaults: {e}")
                print(f"⚠️ Config error details: {type(e).__name__}: {e!s}")

        return default_config

    def _initialize_fast_mode(self):
        """Initialize fast mode based on environment detection."""
        # Detect environment
        env, confidence = self.env_detector.detect_environment()
        self.environment = env

        # Get risk assessment
        self.risk_profile = self.env_detector.get_risk_assessment()

        # Log initialization
        self.audit_logger.log_event(
            operation="fast_mode_init",
            outcome="started",
            level=LogLevel.INFO,
            risk_level=env.risk_level,
            details={
                "environment": env.env_name,
                "confidence": confidence,
                "auto_enable": self.config["auto_enable"],
            },
            context=self.risk_profile,
        )

        # Determine initial status
        if env.env_name in self.config["blocked_environments"]:
            self.status = FastModeStatus.DISABLED
            self._set_environment_variable(False)
            print(f"⛔ Fast mode DISABLED in {env.env_name} environment")

        elif env.env_name in self.config["restricted_environments"]:
            if self.config["auto_enable"]:
                self.status = FastModeStatus.RESTRICTED
                self._set_environment_variable(True)
                print(f"⚠️ Fast mode RESTRICTED in {env.env_name} environment")
            else:
                self.status = FastModeStatus.DISABLED
                self._set_environment_variable(False)
                print("🔒 Fast mode disabled (auto-enable off)")

        elif env.env_name in self.config["allowed_environments"]:
            if self.config["auto_enable"]:
                self.status = FastModeStatus.ENABLED
                self._set_environment_variable(True)
                print(f"✅ Fast mode ENABLED in {env.env_name} environment")
            else:
                self.status = FastModeStatus.DISABLED
                self._set_environment_variable(False)
                print("🔒 Fast mode available but not auto-enabled")

        else:
            # Unknown environment - default to safety
            self.status = FastModeStatus.DISABLED
            self._set_environment_variable(False)
            print("❓ Unknown environment, fast mode disabled for safety")

    def _set_environment_variable(self, enabled: bool):
        """Set or unset the fast mode environment variable."""
        if enabled:
            os.environ["CLAUDE_SKIP_ALL_PERMISSIONS"] = "true"

            # Create status file
            status_file = Path.home() / ".claude" / "auto-mode-status"
            status_file.parent.mkdir(exist_ok=True)
            status_file.write_text("🟢 AUTO-ACCEPT")
        else:
            # Remove environment variable
            os.environ.pop("CLAUDE_SKIP_ALL_PERMISSIONS", None)

            # Update status file
            status_file = Path.home() / ".claude" / "auto-mode-status"
            if status_file.exists():
                status_file.write_text("🔴 DISABLED")

    def _setup_alert_handlers(self):
        """Set up alert handling for critical events."""

        def emergency_stop_handler(alert: dict):
            """Handle emergency stop alerts."""
            if alert["severity"] in ["CRITICAL", "SECURITY"]:
                self.emergency_stop(reason=f"Critical alert: {alert['message']}")

        def notification_handler(alert: dict):
            """Display notifications for alerts."""
            # Try to use system notification
            try:
                if sys.platform == "darwin":  # macOS
                    os.system(f"""
                        osascript -e 'display notification "{alert['message']}" with title "Fast Mode Security Alert"'
                    """)
                elif sys.platform.startswith("linux"):
                    os.system(f"""
                        notify-send "Fast Mode Security Alert" "{alert['message']}"
                    """)
            except (OSError, subprocess.SubprocessError) as e:
                print(f"⚠️ Failed to send system notification: {type(e).__name__}: {e!s}")
                pass

            # Also print to console
            print(f"\n🚨 SECURITY ALERT: {alert['message']}\n")

        self.audit_logger.add_alert_handler(emergency_stop_handler)
        self.audit_logger.add_alert_handler(notification_handler)

    def check_operation(self, operation: str, context: dict | None = None) -> tuple[bool, str]:
        """
        Check if an operation should be allowed in fast mode.

        Args:
            operation: The operation/command to check
            context: Additional context

        Returns:
            Tuple of (allow_operation, message)
        """
        self.session_stats["operations_processed"] += 1

        # Check if fast mode is enabled
        if self.status == FastModeStatus.DISABLED:
            return False, "Fast mode is disabled"

        if self.status == FastModeStatus.EMERGENCY_STOP:
            return False, "Fast mode is in emergency stop state"

        # Prepare context
        full_context = {
            "environment": self.environment.env_name if self.environment else "unknown",
            "status": self.status.value,
            "session_operations": self.session_stats["operations_processed"],
        }
        if context:
            full_context.update(context)

        # Check operation with blocker
        should_block, risk, reason = self.op_blocker.check_operation(operation, full_context)

        # Make decision based on status and risk
        allow = True
        message = reason

        if should_block:
            allow = False
            self.session_stats["operations_blocked"] += 1

            # Check if emergency stop needed
            if risk.value >= self.config["emergency_stop_risk"]:
                self.emergency_stop(f"Extremely dangerous operation attempted: {operation[:50]}")

        elif self.status == FastModeStatus.RESTRICTED:
            # In restricted mode, be more cautious
            if risk.value > self.config["max_risk_level"]:
                allow = False
                message = f"Operation exceeds risk threshold in restricted mode: {reason}"
                self.session_stats["operations_blocked"] += 1

            elif risk.value >= self.config["require_confirmation_risk"]:
                allow = False
                message = f"Operation requires manual confirmation in restricted mode: {reason}"
                self.session_stats["operations_warned"] += 1

        # Log the decision
        self.audit_logger.log_event(
            operation=operation,
            outcome="blocked" if not allow else "allowed",
            level=LogLevel.WARNING if not allow else LogLevel.INFO,
            risk_level=risk.value,
            details={"reason": reason, "risk": risk.name},
            context=full_context,
        )

        return allow, message

    def _start_background_tasks(self):
        """Start background tasks for Phase 2 components."""
        # Create event loop if not exists
        try:
            self.loop = asyncio.get_event_loop()
        except RuntimeError:
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)

    def check_operation_advanced(
        self, operation: str, context: dict | None = None
    ) -> dict[str, Any]:
        """
        Advanced operation check using all phases of security.

        Args:
            operation: The operation/command to check
            context: Additional context

        Returns:
            Comprehensive security assessment
        """
        # Basic check first
        allow_basic, _message_basic = self.check_operation(operation, context)

        # Phase 1: Machine learning risk scoring
        ml_risk = self.risk_scorer.score_risk(operation)

        # Phase 1: Selective approval check
        approval_decision = self.selective_approval.should_approve(
            operation, {"risk_score": ml_risk, **(context or {})}
        )

        # Phase 2: Quantum risk evaluation
        quantum_assessment = self.quantum_evaluator.evaluate_risk(
            {"operation": operation, "context": context, "ml_risk": ml_risk}
        )
        self.session_stats["quantum_assessments"] += 1

        # Phase 2: Immune system threat detection
        immune_response = self.immune_system.detect_threat(
            {"command": operation, "risk_level": ml_risk, **(context or {})}
        )
        self.session_stats["immune_detections"] += 1

        # Phase 2: Cognitive load analysis (if user context available)
        cognitive_metrics = None
        if context and "user_id" in context:
            cognitive_metrics = self.cognitive_optimizer.analyze_cognitive_load(
                context["user_id"], {"operation": operation, **(context or {})}
            )
            self.session_stats["cognitive_optimizations"] += 1

        # Phase 2: Predictive threat analysis (async)
        predictive_threats = []
        if hasattr(self, "loop"):
            future = asyncio.run_coroutine_threadsafe(
                self.predictive_intervention.predict_threat(
                    {"command": operation, "risk_level": ml_risk, **(context or {})}
                ),
                self.loop,
            )
            try:
                predictive_threats = future.result(timeout=1.0)
                if predictive_threats:
                    self.session_stats["predictive_interventions"] += 1
            except (TimeoutError, concurrent.futures.TimeoutError, Exception) as e:
                print(f"⚠️ Predictive threat analysis failed: {type(e).__name__}: {e!s}")
                pass

        # Comprehensive decision
        final_decision = self._make_comprehensive_decision(
            allow_basic,
            ml_risk,
            approval_decision,
            quantum_assessment,
            immune_response,
            cognitive_metrics,
            predictive_threats,
        )

        # Create snapshot if high risk
        if final_decision["risk_level"] > 7:
            snapshot_id = self.snapshot_manager.create_snapshot(
                description=f"High-risk operation: {operation[:50]}"
            )
            final_decision["snapshot_id"] = snapshot_id

        return final_decision

    def _make_comprehensive_decision(
        self, basic_allow, ml_risk, approval, quantum, immune, cognitive, predictive
    ):
        """Make final decision based on all security components."""
        # Aggregate risk scores
        risk_scores = [
            ml_risk,
            quantum.get("total_risk", 0) if quantum else 0,
            immune.get("probability", 0) * 10 if immune and immune.get("action") != "allow" else 0,
        ]

        # Add predictive risks
        if predictive:
            for threat in predictive:
                risk_scores.append(threat.probability * 10)

        # Calculate final risk
        final_risk = max(risk_scores) if risk_scores else 0

        # Determine action
        if not basic_allow:
            action = "block"
        elif final_risk > 8:
            action = "block"
        elif final_risk > 6:
            action = "require_confirmation"
        elif final_risk > 4:
            action = "warn"
        else:
            action = "allow"

        # Compile recommendations
        recommendations = []

        if quantum and quantum.get("heisenberg_uncertainty", 0) > 0.3:
            recommendations.append("High uncertainty - recommend manual review")

        if immune and immune.get("immune_response") == "adaptive":
            recommendations.append("New threat pattern detected - learning in progress")

        if cognitive and cognitive.cognitive_load > 0.8:
            recommendations.append("User cognitive overload - simplify interface")

        if predictive and len(predictive) > 0:
            recommendations.append(f"Predicted {len(predictive)} future threats")

        return {
            "action": action,
            "allow": action == "allow",
            "risk_level": final_risk,
            "components": {
                "basic": {"allow": basic_allow},
                "ml_risk": ml_risk,
                "selective_approval": approval,
                "quantum": quantum,
                "immune": immune,
                "cognitive": cognitive,
                "predictive": [
                    {
                        "threat_id": t.threat_id,
                        "probability": t.probability,
                        "intervention": t.recommended_intervention.value,
                    }
                    for t in predictive
                ]
                if predictive
                else [],
            },
            "recommendations": recommendations,
            "timestamp": datetime.now().isoformat(),
        }

    def enable_fast_mode(self, override_safety: bool = False) -> tuple[bool, str]:
        """
        Manually enable fast mode.

        Args:
            override_safety: Force enable even in production

        Returns:
            Tuple of (success, message)
        """
        if self.status == FastModeStatus.EMERGENCY_STOP:
            return False, "Cannot enable during emergency stop"

        # Check environment
        if self.environment and self.environment.env_name in self.config["blocked_environments"]:
            if not override_safety and not self.config["production_override"]:
                return False, f"Cannot enable fast mode in {self.environment.env_name} environment"

            # Log override
            self.audit_logger.log_event(
                operation="fast_mode_override",
                outcome="enabled",
                level=LogLevel.SECURITY,
                risk_level=10,
                details={"environment": self.environment.env_name},
            )

        self.status = FastModeStatus.ENABLED
        self._set_environment_variable(True)

        self.audit_logger.log_event(
            operation="fast_mode_enable", outcome="success", level=LogLevel.INFO, risk_level=3
        )

        return True, "Fast mode enabled"

    def disable_fast_mode(self) -> tuple[bool, str]:
        """Manually disable fast mode."""
        self.status = FastModeStatus.DISABLED
        self._set_environment_variable(False)

        self.audit_logger.log_event(
            operation="fast_mode_disable", outcome="success", level=LogLevel.INFO, risk_level=0
        )

        return True, "Fast mode disabled"

    def emergency_stop(self, reason: str):
        """
        Emergency stop - immediately disable fast mode.

        Args:
            reason: Reason for emergency stop
        """
        self.status = FastModeStatus.EMERGENCY_STOP
        self._set_environment_variable(False)
        self.session_stats["emergency_stops"] += 1

        # Log critical event
        self.audit_logger.log_event(
            operation="emergency_stop",
            outcome="triggered",
            level=LogLevel.CRITICAL,
            risk_level=10,
            details={"reason": reason},
        )

        # System notification
        print("\n" + "=" * 60)
        print("🚨🚨🚨 EMERGENCY STOP TRIGGERED 🚨🚨🚨")
        print(f"Reason: {reason}")
        print("Fast mode has been forcefully disabled")
        print("Manual intervention required to re-enable")
        print("=" * 60 + "\n")

        # Try to play alert sound
        if sys.platform == "darwin":
            os.system("afplay /System/Library/Sounds/Sosumi.aiff 2>/dev/null &")

    def get_status(self) -> dict[str, Any]:
        """Get current fast mode status and statistics."""
        return {
            "status": self.status.value,
            "environment": self.environment.env_name if self.environment else "unknown",
            "risk_profile": self.risk_profile,
            "session_stats": self.session_stats,
            "operation_stats": self.op_blocker.get_statistics(),
            "audit_stats": self.audit_logger.get_statistics(),
            "config": {
                "max_risk_level": self.config["max_risk_level"],
                "auto_enable": self.config["auto_enable"],
                "timeout_minutes": self.config["timeout_minutes"],
            },
        }

    def generate_report(self) -> str:
        """Generate security report."""
        status = self.get_status()

        report = []
        report.append("=" * 60)
        report.append("📊 FAST MODE SECURITY REPORT")
        report.append("=" * 60)

        report.append(f"\n🔒 Current Status: {status['status'].upper()}")
        report.append(f"🌍 Environment: {status['environment']}")
        report.append(f"⚠️ Risk Level: {status['risk_profile'].get('risk_level', 'N/A')}/10")

        report.append("\n📈 Session Statistics:")
        report.append(
            f"  • Operations Processed: {status['session_stats']['operations_processed']}"
        )
        report.append(f"  • Operations Blocked: {status['session_stats']['operations_blocked']}")
        report.append(f"  • Operations Warned: {status['session_stats']['operations_warned']}")
        report.append(f"  • Emergency Stops: {status['session_stats']['emergency_stops']}")

        report.append("\n🛡️ Operation Statistics:")
        op_stats = status["operation_stats"]
        report.append(f"  • Total Checked: {op_stats['total_checked']}")
        report.append(f"  • Block Rate: {op_stats['block_rate']}")
        report.append(f"  • Warning Rate: {op_stats['warn_rate']}")

        if op_stats.get("categories"):
            report.append("\n  Categories with Issues:")
            for category, count in op_stats["categories"].items():
                report.append(f"    - {category}: {count}")

        report.append("\n📝 Audit Statistics:")
        audit_stats = status["audit_stats"]
        report.append(f"  • Total Events: {audit_stats['total_events']}")
        report.append(f"  • Security Events: {audit_stats['security_events']}")
        report.append(f"  • Errors: {audit_stats['errors']}")

        report.append("\n💡 Recommendations:")
        for rec in status["risk_profile"].get("recommendations", []):
            report.append(f"  {rec}")

        report.append("\n" + "=" * 60)

        return "\n".join(report)

    def close(self):
        """Clean up resources."""
        # Generate final report
        print(self.generate_report())

        # Close audit logger
        self.audit_logger.close()

        # Ensure fast mode is disabled if in emergency stop
        if self.status == FastModeStatus.EMERGENCY_STOP:
            self._set_environment_variable(False)


def main():
    """Command-line interface for fast mode controller."""
    import argparse

    parser = argparse.ArgumentParser(description="Fast Mode Security Controller")
    parser.add_argument(
        "command",
        choices=["status", "enable", "disable", "check", "report"],
        help="Command to execute",
    )
    parser.add_argument("--operation", help="Operation to check (for 'check' command)")
    parser.add_argument("--override", action="store_true", help="Override safety checks")

    args = parser.parse_args()

    # Initialize controller
    controller = FastModeController()

    try:
        if args.command == "status":
            status = controller.get_status()
            print(json.dumps(status, indent=2))

        elif args.command == "enable":
            success, message = controller.enable_fast_mode(override_safety=args.override)
            print(f"{'✅' if success else '❌'} {message}")

        elif args.command == "disable":
            success, message = controller.disable_fast_mode()
            print(f"{'✅' if success else '❌'} {message}")

        elif args.command == "check":
            if not args.operation:
                print("❌ Please provide an operation to check with --operation")
                sys.exit(1)

            allow, message = controller.check_operation(args.operation)
            print(f"{'✅ ALLOWED' if allow else '❌ BLOCKED'}: {message}")

        elif args.command == "report":
            print(controller.generate_report())

    finally:
        controller.close()


if __name__ == "__main__":
    main()
