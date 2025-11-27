"""
Risk Scorer
===========

Dynamic risk assessment system using machine learning and pattern analysis.
Provides context-aware risk scoring for operations.

Features:
1. Machine learning-based risk prediction
2. Context-dependent weighting
3. Time-based risk adjustment
4. Cumulative risk tracking
5. Anomaly detection
"""

import hashlib
import json
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np


class RiskFactor(Enum):
    """Risk factor categories"""

    OPERATION_TYPE = "operation_type"
    ENVIRONMENT = "environment"
    TIME_OF_DAY = "time_of_day"
    USER_HISTORY = "user_history"
    SYSTEM_STATE = "system_state"
    PATTERN_MATCH = "pattern_match"
    ANOMALY = "anomaly"
    CUMULATIVE = "cumulative"


@dataclass
class RiskProfile:
    """Risk profile for an operation"""

    base_risk: float
    factors: dict[str, float] = field(default_factory=dict)
    weighted_risk: float = 0.0
    confidence: float = 0.0
    anomaly_score: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def calculate_total_risk(self) -> float:
        """Calculate total risk score (0-10)"""
        total = self.base_risk

        for _factor, score in self.factors.items():
            total += score

        # Add anomaly score
        total += self.anomaly_score * 2  # Anomalies have higher weight

        # Normalize to 0-10 scale
        return min(10.0, max(0.0, total))


class RiskScorer:
    """
    Advanced risk scoring system with ML capabilities.
    """

    def __init__(self, config_path: str | None = None) -> None:
        self.config_path = config_path or "risk_config.json"
        self.config = self._load_config()

        # Historical data for learning
        self.operation_history = deque(maxlen=10000)
        self.risk_outcomes = defaultdict(list)  # operation -> outcomes

        # Pattern database
        self.known_patterns = self._load_patterns()
        self.anomaly_threshold = 2.5  # Standard deviations

        # Time-based risk factors
        self.high_risk_hours = set(range(0, 6))  # 00:00 - 06:00
        self.low_risk_hours = set(range(9, 17))  # 09:00 - 17:00

        # Cumulative risk tracking
        self.session_risk = 0.0
        self.recent_operations = deque(maxlen=100)
        self.risk_velocity = 0.0  # Rate of risk increase

        # ML model weights (simplified neural network weights)
        self.weights = self._initialize_weights()

        # Statistics
        self.stats = {
            "total_scored": 0,
            "high_risk_detected": 0,
            "anomalies_detected": 0,
            "avg_risk_score": 0.0,
        }

    def _load_config(self) -> dict:
        """Load risk scoring configuration"""
        config_file = Path(self.config_path)

        default_config = {
            "base_risk_weights": {
                "filesystem": 3.0,
                "database": 4.0,
                "network": 3.5,
                "security": 5.0,
                "system": 4.5,
                "git": 2.0,
            },
            "factor_weights": {
                "environment": 2.0,
                "time_of_day": 1.0,
                "user_history": 1.5,
                "system_state": 1.5,
                "pattern_match": 2.5,
                "anomaly": 3.0,
                "cumulative": 1.0,
            },
            "thresholds": {"low": 3.0, "medium": 5.0, "high": 7.0, "critical": 9.0},
            "ml_enabled": True,
            "anomaly_detection": True,
        }

        if config_file.exists():
            try:
                with config_file.open() as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except Exception as e:
                print(f"⚠️ Failed to load risk config: {e}")

        return default_config

    def _load_patterns(self) -> dict[str, dict]:
        """Load known risk patterns"""
        patterns = {
            "mass_deletion": {
                "regex": r"(rm|del|delete).*(\*|--recursive|-r)",
                "risk_modifier": 3.0,
            },
            "privilege_escalation": {
                "regex": r"(sudo|su\s|chmod\s+[67]77|chown\s+root)",
                "risk_modifier": 4.0,
            },
            "data_exfiltration": {"regex": r"(scp|rsync|curl|wget).*(@|://)", "risk_modifier": 3.5},
            "system_modification": {
                "regex": r"(systemctl|service|init\.d|rc\.d)",
                "risk_modifier": 3.0,
            },
            "credential_exposure": {
                "regex": r"(password|token|secret|key|api_key)\s*=",
                "risk_modifier": 4.5,
            },
        }

        return patterns

    def _initialize_weights(self) -> np.ndarray:
        """Initialize ML model weights"""
        # Simple 3-layer neural network weights
        # Input: 8 features, Hidden: 16 neurons, Output: 1 risk score
        np.random.seed(42)

        weights = {
            "input_hidden": np.random.randn(8, 16) * 0.1,
            "hidden_output": np.random.randn(16, 1) * 0.1,
            "bias_hidden": np.zeros(16),
            "bias_output": np.zeros(1),
        }

        return weights

    def score_operation(
        self, operation: str, category: str, context: dict[str, Any]
    ) -> RiskProfile:
        """
        Calculate comprehensive risk score for an operation.

        Args:
            operation: The operation to score
            category: Operation category
            context: Additional context (environment, user, etc.)

        Returns:
            RiskProfile with detailed scoring
        """
        self.stats["total_scored"] += 1

        # Create risk profile
        profile = RiskProfile(base_risk=self._calculate_base_risk(operation, category))

        # Calculate risk factors
        profile.factors[RiskFactor.ENVIRONMENT.value] = self._score_environment(context)
        profile.factors[RiskFactor.TIME_OF_DAY.value] = self._score_time()
        profile.factors[RiskFactor.USER_HISTORY.value] = self._score_user_history(operation)
        profile.factors[RiskFactor.SYSTEM_STATE.value] = self._score_system_state(context)
        profile.factors[RiskFactor.PATTERN_MATCH.value] = self._score_patterns(operation)
        profile.factors[RiskFactor.CUMULATIVE.value] = self._score_cumulative()

        # Detect anomalies
        if self.config["anomaly_detection"]:
            profile.anomaly_score = self._detect_anomaly(operation, profile)
            profile.factors[RiskFactor.ANOMALY.value] = profile.anomaly_score

        # Use ML model if enabled
        if self.config["ml_enabled"]:
            ml_risk = self._predict_with_ml(profile)
            profile.weighted_risk = ml_risk
        else:
            # Simple weighted average
            profile.weighted_risk = self._calculate_weighted_risk(profile)

        # Calculate confidence
        profile.confidence = self._calculate_confidence(profile)

        # Generate recommendations
        profile.recommendations = self._generate_recommendations(profile)

        # Update tracking
        self._update_tracking(operation, profile)

        # Update statistics
        total_risk = profile.calculate_total_risk()
        if total_risk >= self.config["thresholds"]["high"]:
            self.stats["high_risk_detected"] += 1
        if profile.anomaly_score > 0:
            self.stats["anomalies_detected"] += 1

        # Update average
        n = self.stats["total_scored"]
        self.stats["avg_risk_score"] = (self.stats["avg_risk_score"] * (n - 1) + total_risk) / n

        return profile

    def _calculate_base_risk(self, operation: str, category: str) -> float:
        """Calculate base risk from operation type"""
        base_weights = self.config["base_risk_weights"]

        # Get category weight
        base_risk = base_weights.get(category, 2.0)

        # Adjust based on operation keywords
        dangerous_keywords = [
            ("rm -rf", 3.0),
            ("DROP", 3.0),
            ("DELETE", 2.0),
            ("sudo", 2.0),
            ("force", 1.5),
            ("--no-", 1.5),
            ("override", 1.5),
        ]

        operation_lower = operation.lower()
        for keyword, modifier in dangerous_keywords:
            if keyword.lower() in operation_lower:
                base_risk += modifier

        return min(10.0, base_risk)

    def _score_environment(self, context: dict) -> float:
        """Score risk based on environment"""
        env = context.get("environment", "unknown")

        env_risks = {
            "production": 3.0,
            "staging": 2.0,
            "testing": 1.0,
            "development": 0.5,
            "local": 0.0,
            "unknown": 2.5,
        }

        return env_risks.get(env, 2.5) * self.config["factor_weights"]["environment"]

    def _score_time(self) -> float:
        """Score risk based on time of day"""
        current_hour = datetime.now().hour

        if current_hour in self.high_risk_hours:
            # Late night/early morning - higher risk
            return 2.0 * self.config["factor_weights"]["time_of_day"]
        elif current_hour in self.low_risk_hours:
            # Business hours - lower risk
            return 0.0
        else:
            # Evening/weekend - medium risk
            return 1.0 * self.config["factor_weights"]["time_of_day"]

    def _score_user_history(self, operation: str) -> float:
        """Score based on user's historical patterns"""
        # Check if similar operation was performed before
        operation_hash = self._hash_operation(operation)

        if operation_hash in self.risk_outcomes:
            outcomes = self.risk_outcomes[operation_hash]

            # Calculate success rate
            if outcomes:
                failures = sum(1 for o in outcomes if o < 0)
                failure_rate = failures / len(outcomes)

                return failure_rate * 3.0 * self.config["factor_weights"]["user_history"]

        # New operation - slight risk increase
        return 0.5 * self.config["factor_weights"]["user_history"]

    def _score_system_state(self, context: dict) -> float:
        """Score based on current system state"""
        risk = 0.0

        # Check resource usage
        cpu_usage = context.get("cpu_usage", 0)
        memory_usage = context.get("memory_usage", 0)

        if cpu_usage > 80 or memory_usage > 80:
            risk += 1.0  # System under stress

        # Check active sessions
        active_sessions = context.get("active_sessions", 1)
        if active_sessions > 5:
            risk += 0.5  # Multiple users active

        # Check time since last backup
        last_backup = context.get("last_backup_hours", 0)
        if last_backup > 24:
            risk += 1.0  # No recent backup

        return risk * self.config["factor_weights"]["system_state"]

    def _score_patterns(self, operation: str) -> float:
        """Score based on pattern matching"""
        import re

        total_risk = 0.0

        for _pattern_name, pattern_data in self.known_patterns.items():
            if re.search(pattern_data["regex"], operation, re.IGNORECASE):
                total_risk += pattern_data["risk_modifier"]

        return total_risk * self.config["factor_weights"]["pattern_match"]

    def _score_cumulative(self) -> float:
        """Score based on cumulative session risk"""
        # Calculate risk velocity (rate of increase)
        if len(self.recent_operations) >= 10:
            recent_risks = [op["risk"] for op in list(self.recent_operations)[-10:]]

            # Calculate trend
            if len(recent_risks) >= 2:
                trend = (recent_risks[-1] - recent_risks[0]) / len(recent_risks)

                if trend > 0.5:  # Risk increasing rapidly
                    return 2.0 * self.config["factor_weights"]["cumulative"]
                elif trend > 0.2:
                    return 1.0 * self.config["factor_weights"]["cumulative"]

        # Check total session risk
        if self.session_risk > 50:
            return 1.5 * self.config["factor_weights"]["cumulative"]
        elif self.session_risk > 20:
            return 0.5 * self.config["factor_weights"]["cumulative"]

        return 0.0

    def _detect_anomaly(self, operation: str, profile: RiskProfile) -> float:
        """Detect anomalous operations"""
        if len(self.operation_history) < 100:
            return 0.0  # Not enough data

        # Extract features
        features = self._extract_features(operation, profile)

        # Calculate statistical anomaly
        historical_features = [
            self._extract_features(op["operation"], op["profile"])
            for op in list(self.operation_history)[-100:]
        ]

        if historical_features:
            # Calculate mean and std for each feature
            historical_array = np.array(historical_features)
            mean = np.mean(historical_array, axis=0)
            std = np.std(historical_array, axis=0) + 1e-6  # Avoid division by zero

            # Calculate z-score
            z_scores = np.abs((features - mean) / std)

            # Check if any feature is anomalous
            max_z_score = np.max(z_scores)

            if max_z_score > self.anomaly_threshold:
                # Scale to 0-3 range
                return min(3.0, (max_z_score - self.anomaly_threshold) / 2)

        return 0.0

    def _extract_features(self, operation: str, profile: RiskProfile) -> np.ndarray:
        """Extract features for ML model"""
        features = [
            profile.base_risk,
            len(operation),
            operation.count(" "),  # Complexity
            operation.count("|"),  # Pipes
            operation.count("*"),  # Wildcards
            operation.count("/"),  # Paths
            sum(1 for c in operation if c.isupper()) / max(len(operation), 1),  # Capital ratio
            sum(profile.factors.values()),
        ]

        return np.array(features)

    def _predict_with_ml(self, profile: RiskProfile) -> float:
        """Use ML model to predict risk"""
        # Extract features
        features = self._extract_features("", profile)

        # Simple forward pass through neural network
        hidden = np.tanh(
            np.dot(features, self.weights["input_hidden"]) + self.weights["bias_hidden"]
        )

        output = np.dot(hidden, self.weights["hidden_output"]) + self.weights["bias_output"]

        # Sigmoid activation for 0-10 range
        risk = 10 / (1 + np.exp(-output[0]))

        return float(risk)

    def _calculate_weighted_risk(self, profile: RiskProfile) -> float:
        """Calculate weighted risk score"""
        total = profile.base_risk

        for factor, score in profile.factors.items():
            weight = self.config["factor_weights"].get(factor, 1.0)
            total += score * weight

        return min(10.0, total)

    def _calculate_confidence(self, profile: RiskProfile) -> float:
        """Calculate confidence in risk assessment"""
        # Base confidence on amount of data
        data_confidence = min(1.0, len(self.operation_history) / 1000)

        # Adjust based on anomaly detection
        if profile.anomaly_score > 0:
            # Less confident about anomalies
            anomaly_penalty = profile.anomaly_score / 10
            data_confidence *= 1 - anomaly_penalty

        # Adjust based on pattern matches
        if profile.factors.get(RiskFactor.PATTERN_MATCH.value, 0) > 0:
            # More confident about known patterns
            data_confidence = min(1.0, data_confidence + 0.2)

        return data_confidence

    def _generate_recommendations(self, profile: RiskProfile) -> list[str]:
        """Generate risk mitigation recommendations"""
        recommendations = []
        total_risk = profile.calculate_total_risk()

        if total_risk >= self.config["thresholds"]["critical"]:
            recommendations.append("⛔ CRITICAL RISK: Manual review required")
            recommendations.append("📸 Create snapshot before proceeding")
            recommendations.append("👤 Require senior approval")

        elif total_risk >= self.config["thresholds"]["high"]:
            recommendations.append("⚠️ HIGH RISK: Proceed with caution")
            recommendations.append("📸 Automatic snapshot recommended")
            recommendations.append("⏱️ Add delay before execution")

        elif total_risk >= self.config["thresholds"]["medium"]:
            recommendations.append("🔍 MEDIUM RISK: Review operation")
            recommendations.append("📝 Log operation details")

        # Specific recommendations based on factors
        if profile.factors.get(RiskFactor.TIME_OF_DAY.value, 0) > 1:
            recommendations.append("🕐 Consider scheduling during business hours")

        if profile.factors.get(RiskFactor.ANOMALY.value, 0) > 0:
            recommendations.append("🔍 Anomaly detected - extra verification needed")

        if profile.factors.get(RiskFactor.CUMULATIVE.value, 0) > 1:
            recommendations.append("📊 High cumulative risk - consider session break")

        return recommendations

    def _hash_operation(self, operation: str) -> str:
        """Create hash of operation for tracking"""
        # Normalize operation
        normalized = operation.lower().strip()

        # Remove variable parts (paths, numbers)
        import re

        normalized = re.sub(r"/[^\s]+", "/PATH", normalized)
        normalized = re.sub(r"\d+", "NUM", normalized)

        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def _update_tracking(self, operation: str, profile: RiskProfile) -> None:
        """Update risk tracking data"""
        # Add to history
        self.operation_history.append(
            {"operation": operation, "profile": profile, "timestamp": datetime.now()}
        )

        # Update recent operations
        self.recent_operations.append(
            {"risk": profile.calculate_total_risk(), "timestamp": datetime.now()}
        )

        # Update session risk
        self.session_risk += profile.calculate_total_risk()

        # Update risk velocity
        if len(self.recent_operations) >= 2:
            recent = list(self.recent_operations)[-10:]
            if len(recent) >= 2:
                time_diff = (recent[-1]["timestamp"] - recent[0]["timestamp"]).total_seconds()
                if time_diff > 0:
                    risk_diff = recent[-1]["risk"] - recent[0]["risk"]
                    self.risk_velocity = risk_diff / time_diff

    def update_outcome(self, operation: str, success: bool) -> None:
        """Update risk model with operation outcome"""
        operation_hash = self._hash_operation(operation)

        # Record outcome (1 for success, -1 for failure)
        outcome = 1 if success else -1
        self.risk_outcomes[operation_hash].append(outcome)

        # Limit history size
        if len(self.risk_outcomes[operation_hash]) > 100:
            self.risk_outcomes[operation_hash] = self.risk_outcomes[operation_hash][-50:]

    def get_statistics(self) -> dict:
        """Get risk scoring statistics"""
        return {
            **self.stats,
            "session_risk": self.session_risk,
            "risk_velocity": self.risk_velocity,
            "operations_tracked": len(self.operation_history),
            "patterns_loaded": len(self.known_patterns),
            "anomaly_threshold": self.anomaly_threshold,
        }

    def reset_session(self) -> None:
        """Reset session risk tracking"""
        self.session_risk = 0.0
        self.recent_operations.clear()
        self.risk_velocity = 0.0
        print("🔄 Session risk reset")


if __name__ == "__main__":
    # Test the risk scorer
    scorer = RiskScorer()

    print("📊 Risk Scorer Test")
    print("=" * 50)

    # Test operations
    test_cases = [
        ("ls -la", "filesystem", {"environment": "local"}),
        ("rm -rf /tmp/*", "filesystem", {"environment": "development"}),
        ("DROP DATABASE prod_backup", "database", {"environment": "production"}),
        ("sudo chmod 777 /etc/passwd", "security", {"environment": "production"}),
        ("git push --force origin main", "git", {"environment": "staging"}),
    ]

    for operation, category, context in test_cases:
        print(f"\n📝 Operation: {operation}")
        print(f"   Category: {category}")
        print(f"   Context: {context}")

        profile = scorer.score_operation(operation, category, context)

        print("\n   Risk Profile:")
        print(f"   • Base Risk: {profile.base_risk:.1f}")
        print(f"   • Total Risk: {profile.calculate_total_risk():.1f}/10")
        print(f"   • Confidence: {profile.confidence:.1%}")
        print(f"   • Anomaly Score: {profile.anomaly_score:.2f}")

        print("\n   Risk Factors:")
        for factor, score in profile.factors.items():
            if score > 0:
                print(f"   • {factor}: +{score:.1f}")

        if profile.recommendations:
            print("\n   Recommendations:")
            for rec in profile.recommendations:
                print(f"   {rec}")

    # Show statistics
    print("\n" + "=" * 50)
    print("📈 Statistics:")
    stats = scorer.get_statistics()
    print(json.dumps(stats, indent=2, default=str))
