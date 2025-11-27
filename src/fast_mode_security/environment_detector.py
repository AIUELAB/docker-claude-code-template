"""
Environment Detector
====================

Detects the current environment (production, staging, development, local)
and applies appropriate safety measures for fast mode.

Detection methods:
1. Environment variables (NODE_ENV, CLAUDE_ENV, etc.)
2. Hostname patterns
3. File system markers
4. Network configuration
5. Process information
"""

import json
import os
import socket
import subprocess
from enum import Enum
from pathlib import Path


class Environment(Enum):
    """Environment types with risk levels"""

    PRODUCTION = ("production", 10)  # Highest risk
    STAGING = ("staging", 7)
    TESTING = ("testing", 5)
    DEVELOPMENT = ("development", 3)
    LOCAL = ("local", 1)  # Lowest risk

    def __init__(self, name: str, risk_level: int) -> None:
        self.env_name = name
        self.risk_level = risk_level


class EnvironmentDetector:
    """
    Sophisticated environment detection with multiple heuristics.
    """

    def __init__(self, config_path: str | None = None) -> None:
        self.config_path = config_path or "fast_mode_config.json"
        self.detection_cache: dict[str, tuple[Environment, float]] = {}
        self.confidence_scores: dict[Environment, float] = {}

        # Production indicators
        self.production_indicators = {
            "env_vars": ["PRODUCTION", "PROD", "NODE_ENV=production", "DEPLOY_ENV=prod"],
            "hostnames": ["prod", "production", "live", "www"],
            "paths": ["/var/www", "/opt/app", "/srv", "/home/deploy"],
            "files": [".production", "production.lock", ".prod_marker"],
            "ports": [80, 443, 8080],
            "processes": ["nginx", "apache", "gunicorn", "uwsgi"],
        }

        # Development indicators
        self.dev_indicators = {
            "env_vars": ["DEBUG=true", "NODE_ENV=development", "LOCAL_DEV"],
            "hostnames": ["localhost", "local", "dev", "*.local"],
            "paths": ["/Users", "/home/user", "Documents", "Desktop"],
            "files": [".git", "venv", "node_modules", ".env.local"],
            "ports": [3000, 5000, 8000, 8888],
            "processes": ["code", "cursor", "python", "node", "npm"],
        }

    def detect_environment(self) -> tuple[Environment, float]:
        """
        Detect current environment with confidence score.

        Returns:
            Tuple of (Environment, confidence_score)
        """
        scores = {
            Environment.PRODUCTION: 0.0,
            Environment.STAGING: 0.0,
            Environment.TESTING: 0.0,
            Environment.DEVELOPMENT: 0.0,
            Environment.LOCAL: 0.0,
        }

        # Check environment variables (highest weight)
        env_score = self._check_environment_variables()
        for env, score in env_score.items():
            scores[env] += score * 0.4

        # Check hostname patterns
        hostname_score = self._check_hostname()
        for env, score in hostname_score.items():
            scores[env] += score * 0.2

        # Check file system markers
        fs_score = self._check_filesystem_markers()
        for env, score in fs_score.items():
            scores[env] += score * 0.2

        # Check network configuration
        net_score = self._check_network_config()
        for env, score in net_score.items():
            scores[env] += score * 0.1

        # Check running processes
        proc_score = self._check_processes()
        for env, score in proc_score.items():
            scores[env] += score * 0.1

        # Determine environment with highest confidence
        detected_env = max(scores.items(), key=lambda x: x[1])

        # Apply safety threshold
        if detected_env[1] < 0.3:
            # Low confidence, assume production for safety
            return Environment.PRODUCTION, detected_env[1]

        return detected_env[0], detected_env[1]

    def _check_environment_variables(self) -> dict[Environment, float]:
        """Check environment variables for environment indicators."""
        scores = {env: 0.0 for env in Environment}

        # Check production and development indicators
        self._check_indicator_vars(scores)

        # Check CLAUDE_ENV specific variable
        self._check_claude_env_var(scores)

        # Normalize scores
        return self._normalize_scores(scores)

    def _check_indicator_vars(self, scores: dict[Environment, float]) -> None:
        """Check production and development indicator variables."""
        # Check for production indicators
        for indicator in self.production_indicators["env_vars"]:
            if self._matches_env_indicator(indicator):
                scores[Environment.PRODUCTION] += 1.0

        # Check for development indicators
        for indicator in self.dev_indicators["env_vars"]:
            if self._matches_env_indicator(indicator):
                scores[Environment.DEVELOPMENT] += 0.5
                scores[Environment.LOCAL] += 0.5

    def _matches_env_indicator(self, indicator: str) -> bool:
        """Check if environment indicator matches."""
        if "=" in indicator:
            key, val = indicator.split("=", 1)
            return os.getenv(key) == val
        return bool(os.getenv(indicator))

    def _check_claude_env_var(self, scores: dict[Environment, float]) -> None:
        """Check CLAUDE_ENV specific environment variable."""
        claude_env = os.getenv("CLAUDE_ENV")
        if not claude_env:
            return

        env_name = claude_env.lower()
        env_mapping = {
            "prod": Environment.PRODUCTION,
            "stag": Environment.STAGING,
            "test": Environment.TESTING,
            "dev": Environment.DEVELOPMENT,
            "local": Environment.LOCAL,
        }

        for keyword, env_type in env_mapping.items():
            if keyword in env_name:
                scores[env_type] += 2.0
                break

    def _normalize_scores(self, scores: dict[Environment, float]) -> dict[Environment, float]:
        """Normalize environment scores."""
        max_score = max(scores.values()) if any(scores.values()) else 1.0
        if max_score > 0:
            for env in scores:
                scores[env] /= max_score
        return scores

    def _check_hostname(self) -> dict[Environment, float]:
        """Check hostname patterns."""
        scores = {env: 0.0 for env in Environment}

        try:
            hostname = socket.gethostname().lower()
            fqdn = socket.getfqdn().lower()

            # Check patterns
            self._check_production_hostname_patterns(scores, hostname, fqdn)
            self._check_dev_hostname_patterns(scores, hostname, fqdn)
            self._check_localhost_patterns(scores, hostname)

        except Exception:
            # If we can't determine hostname, assume production for safety
            scores[Environment.PRODUCTION] += 0.5

        return self._normalize_scores(scores)

    def _check_production_hostname_patterns(
        self, scores: dict[Environment, float], hostname: str, fqdn: str
    ) -> None:
        """Check production hostname patterns."""
        for pattern in self.production_indicators["hostnames"]:
            if pattern in hostname or pattern in fqdn:
                scores[Environment.PRODUCTION] += 1.0

    def _check_dev_hostname_patterns(
        self, scores: dict[Environment, float], hostname: str, fqdn: str
    ) -> None:
        """Check development hostname patterns."""
        for pattern in self.dev_indicators["hostnames"]:
            if pattern.startswith("*"):
                if hostname.endswith(pattern[1:]) or fqdn.endswith(pattern[1:]):
                    scores[Environment.LOCAL] += 1.0
            elif pattern in hostname or pattern in fqdn:
                scores[Environment.LOCAL] += 1.0
                scores[Environment.DEVELOPMENT] += 0.5

    def _check_localhost_patterns(self, scores: dict[Environment, float], hostname: str) -> None:
        """Check localhost and private IP patterns."""
        if (
            hostname == "localhost"
            or hostname.startswith("127.")
            or hostname.startswith("192.168.")
        ):
            scores[Environment.LOCAL] += 2.0

    def _check_filesystem_markers(self) -> dict[Environment, float]:
        """Check for filesystem markers."""
        scores = {env: 0.0 for env in Environment}
        cwd = os.getcwd()

        # Check paths and files
        self._check_production_paths(scores, cwd)
        self._check_dev_paths(scores, cwd)
        self._check_marker_files(scores)
        self._check_dev_environment_markers(scores)

        return self._normalize_scores(scores)

    def _check_production_paths(self, scores: dict[Environment, float], cwd: str) -> None:
        """Check production path indicators."""
        for path in self.production_indicators["paths"]:
            if path in cwd:
                scores[Environment.PRODUCTION] += 1.0

    def _check_dev_paths(self, scores: dict[Environment, float], cwd: str) -> None:
        """Check development path indicators."""
        for path in self.dev_indicators["paths"]:
            if path in cwd:
                scores[Environment.LOCAL] += 0.5
                scores[Environment.DEVELOPMENT] += 0.5

    def _check_marker_files(self, scores: dict[Environment, float]) -> None:
        """Check for marker files in filesystem."""
        # Production marker files
        for file in self.production_indicators["files"]:
            if Path(file).exists() or Path(f"../{file}").exists():
                scores[Environment.PRODUCTION] += 1.5

        # Development marker files
        for file in self.dev_indicators["files"]:
            if Path(file).exists():
                scores[Environment.LOCAL] += 0.3
                scores[Environment.DEVELOPMENT] += 0.3

    def _check_dev_environment_markers(self, scores: dict[Environment, float]) -> None:
        """Check special development environment markers."""
        if Path(".git").exists() and Path("venv").exists():
            scores[Environment.DEVELOPMENT] += 1.0
            scores[Environment.LOCAL] += 1.0

    def _check_network_config(self) -> dict[Environment, float]:
        """Check network configuration."""
        scores = {env: 0.0 for env in Environment}

        try:
            # Get listening ports
            result = subprocess.run(
                ["netstat", "-tln"], capture_output=True, text=True, timeout=2, check=False
            )

            if result.returncode == 0:
                output = result.stdout

                # Check for production ports
                for port in self.production_indicators["ports"]:
                    if f":{port}" in output:
                        scores[Environment.PRODUCTION] += 0.5

                # Check for development ports
                for port in self.dev_indicators["ports"]:
                    if f":{port}" in output:
                        scores[Environment.DEVELOPMENT] += 0.3
                        scores[Environment.LOCAL] += 0.3

        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Normalize
        max_score = max(scores.values()) if any(scores.values()) else 1.0
        if max_score > 0:
            for env in scores:
                scores[env] /= max_score

        return scores

    def _check_processes(self) -> dict[Environment, float]:
        """Check running processes."""
        scores = {env: 0.0 for env in Environment}

        try:
            # Get process list
            result = subprocess.run(
                ["ps", "aux"], capture_output=True, text=True, timeout=2, check=False
            )

            if result.returncode == 0:
                output = result.stdout.lower()

                # Check for production processes
                for proc in self.production_indicators["processes"]:
                    if proc in output:
                        scores[Environment.PRODUCTION] += 0.5

                # Check for development processes
                for proc in self.dev_indicators["processes"]:
                    if proc in output:
                        scores[Environment.DEVELOPMENT] += 0.3
                        scores[Environment.LOCAL] += 0.3

        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Normalize
        max_score = max(scores.values()) if any(scores.values()) else 1.0
        if max_score > 0:
            for env in scores:
                scores[env] /= max_score

        return scores

    def should_enable_fast_mode(self) -> tuple[bool, str]:
        """
        Determine if fast mode should be enabled based on environment.

        Returns:
            Tuple of (should_enable, reason)
        """
        env, confidence = self.detect_environment()

        if env == Environment.PRODUCTION:
            return False, f"Production environment detected (confidence: {confidence:.1%})"

        if env == Environment.STAGING:
            if confidence > 0.8:
                return (
                    False,
                    f"Staging environment detected with high confidence ({confidence:.1%})",
                )
            else:
                return (
                    False,
                    f"Possible staging environment ({confidence:.1%}), disabled for safety",
                )

        if env == Environment.TESTING:
            return (
                True,
                f"Testing environment detected ({confidence:.1%}), fast mode allowed with restrictions",
            )

        if env in [Environment.DEVELOPMENT, Environment.LOCAL]:
            if confidence > 0.5:
                return True, f"{env.env_name.capitalize()} environment detected ({confidence:.1%})"
            else:
                return (
                    True,
                    f"Likely {env.env_name} environment ({confidence:.1%}), fast mode allowed",
                )

        # Default to safety
        return False, "Unable to determine environment, fast mode disabled for safety"

    def get_risk_assessment(self) -> dict[str, any]:
        """
        Get comprehensive risk assessment for current environment.
        """
        env, confidence = self.detect_environment()
        should_enable, reason = self.should_enable_fast_mode()

        return {
            "environment": env.env_name,
            "risk_level": env.risk_level,
            "confidence": confidence,
            "fast_mode_allowed": should_enable,
            "reason": reason,
            "detection_details": {
                "hostname": socket.gethostname(),
                "cwd": os.getcwd(),
                "user": os.getenv("USER", "unknown"),
                "has_git": Path(".git").exists(),
                "has_venv": Path("venv").exists() or Path(".venv").exists(),
            },
            "recommendations": self._get_recommendations(env, confidence),
        }

    def _get_recommendations(self, env: Environment, confidence: float) -> list[str]:
        """Get safety recommendations based on environment."""
        recommendations = []

        if env == Environment.PRODUCTION:
            recommendations.append("⛔ NEVER enable fast mode in production")
            recommendations.append("🔐 Require explicit approval for all operations")
            recommendations.append("📝 Enable comprehensive audit logging")
            recommendations.append("🔄 Create snapshots before any changes")

        elif env == Environment.STAGING:
            recommendations.append("⚠️ Use fast mode with extreme caution")
            recommendations.append("🔍 Enable operation filtering")
            recommendations.append("⏱️ Set short timeout periods")

        elif env == Environment.TESTING:
            recommendations.append("✅ Fast mode acceptable with restrictions")
            recommendations.append("🚫 Block destructive operations")
            recommendations.append("📊 Monitor resource usage")

        else:  # Development/Local
            recommendations.append("✅ Fast mode generally safe")
            recommendations.append("💾 Regular backups recommended")
            recommendations.append("👀 Review audit logs periodically")

        if confidence < 0.5:
            recommendations.append(
                f"⚠️ Low environment confidence ({confidence:.1%}), apply extra caution"
            )

        return recommendations


if __name__ == "__main__":
    # Test the environment detector
    detector = EnvironmentDetector()

    print("🔍 Environment Detection Report")
    print("=" * 50)

    env, confidence = detector.detect_environment()
    print(f"Detected Environment: {env.env_name}")
    print(f"Confidence: {confidence:.1%}")
    print(f"Risk Level: {env.risk_level}/10")

    should_enable, reason = detector.should_enable_fast_mode()
    print(f"\nFast Mode: {'✅ Allowed' if should_enable else '⛔ Blocked'}")
    print(f"Reason: {reason}")

    print("\n📊 Full Risk Assessment:")
    assessment = detector.get_risk_assessment()
    print(json.dumps(assessment, indent=2, default=str))
