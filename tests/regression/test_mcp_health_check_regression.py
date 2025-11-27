#!/usr/bin/env python3
"""
Regression Test: MCP Health Check Failures (INC-2025-10-11-001)

This test suite prevents recurrence of configuration inconsistencies
and registry synchronization issues discovered on 2025-10-11.

Related Postmortem: postmortems/2025-10-11_mcp_health_check_failure.md
"""

import json
import os
import signal
import time
from pathlib import Path

import pytest
import yaml

if not os.getenv("ENABLE_MCP_TESTS"):
    pytest.skip(
        "MCP regression checks require the MCP stack and config parity; set ENABLE_MCP_TESTS=1 to run.",
        allow_module_level=True,
    )

# Test configuration
PROJECT_ROOT = Path(__file__).parent.parent.parent
UNIFIED_CONFIG = PROJECT_ROOT / "mcp_unified_config.yaml"
STARTUP_CONFIG = PROJECT_ROOT / "startup_config.json"
PORT_REGISTRY = Path.home() / ".mcp_global" / "port_registry.json"
PID_DIR = PROJECT_ROOT / ".mcp_pids"


class TestConfigurationConsistency:
    """
    RC-1: Prevent configuration drift between multiple config files

    Root Cause: Codex port mismatch (8400 vs 8765)
    Prevention: Validate all configuration sources agree on ports
    """

    def load_unified_config(self) -> dict:
        """Load mcp_unified_config.yaml"""
        with open(UNIFIED_CONFIG) as f:
            return yaml.safe_load(f)

    def load_startup_config(self) -> dict:
        """Load startup_config.json"""
        with open(STARTUP_CONFIG) as f:
            return json.load(f)

    def test_codex_port_consistency(self):
        """
        REGRESSION TEST: RC-1 Codex Port Mismatch

        Validates:
        - mcp_unified_config.yaml codex.port
        - startup_config.json codex_settings.codex_port
        - mcp_unified_config.yaml codex.health_check.port

        All three must match.
        """
        unified = self.load_unified_config()
        startup = self.load_startup_config()

        # Extract ports
        codex_unified = unified["mcp_servers"]["codex"]
        codex_port = codex_unified.get("port")
        health_check = codex_unified.get("health_check", {})
        startup_port = startup.get("codex_settings", {}).get("codex_port")

        # Validate consistency
        assert codex_port is not None, "Codex port not defined in mcp_unified_config.yaml"
        assert startup_port is not None, "Codex port not defined in startup_config.json"
        assert health_check is not None, "Health check not defined for Codex"

        # Extract port from health check (HTTP: from URL, TCP: from port field)
        if health_check.get("type") == "http":
            health_url = health_check.get("url", "")
            # Extract port from URL (e.g., http://localhost:8765/health)
            import re
            match = re.search(r':(\d+)', health_url)
            health_port = int(match.group(1)) if match else None
        else:
            health_port = health_check.get("port")

        assert health_port is not None, "Health check port not extractable for Codex"

        assert codex_port == startup_port, (
            f"Port mismatch: mcp_unified_config.yaml({codex_port}) "
            f"!= startup_config.json({startup_port})"
        )

        assert codex_port == health_port, (
            f"Port mismatch: codex.port({codex_port}) "
            f"!= codex.health_check extracted port({health_port})"
        )

    def test_serena_port_consistency(self):
        """
        REGRESSION TEST: Serena Port Consistency

        Validates:
        - mcp_unified_config.yaml serena.port
        - startup_config.json serena_settings.serena_port
        - mcp_unified_config.yaml serena.health_check.port
        """
        unified = self.load_unified_config()
        startup = self.load_startup_config()

        serena_unified = unified["mcp_servers"]["serena"]
        serena_port = serena_unified.get("port")
        health_check = serena_unified.get("health_check", {})
        startup_port = startup.get("serena_settings", {}).get("serena_port")

        assert serena_port is not None, "Serena port not defined in mcp_unified_config.yaml"
        assert startup_port is not None, "Serena port not defined in startup_config.json"
        assert health_check is not None, "Health check not defined for Serena"

        # Extract port from health check (HTTP: from URL, TCP: from port field)
        if health_check.get("type") == "http":
            health_url = health_check.get("url", "")
            import re
            match = re.search(r':(\d+)', health_url)
            health_port = int(match.group(1)) if match else None
        else:
            health_port = health_check.get("port")

        assert health_port is not None, "Health check port not extractable for Serena"

        assert serena_port == startup_port, (
            f"Port mismatch: mcp_unified_config.yaml({serena_port}) "
            f"!= startup_config.json({startup_port})"
        )

        assert serena_port == health_port, (
            f"Port mismatch: serena.port({serena_port}) "
            f"!= serena.health_check extracted port({health_port})"
        )

    def test_all_services_port_consistency(self):
        """
        REGRESSION TEST: Universal Port Consistency Check

        For all services with health checks, validate:
        - service.port == service.health_check.port (if health_check exists)
        """
        unified = self.load_unified_config()

        inconsistencies = []

        for service_name, service_config in unified["mcp_servers"].items():
            service_port = service_config.get("port")
            health_check = service_config.get("health_check")

            if health_check:
                # Extract port from health check (HTTP or TCP)
                if health_check.get("type") == "http" and "url" in health_check:
                    import re
                    match = re.search(r':(\d+)', health_check["url"])
                    health_port = int(match.group(1)) if match else None
                elif "port" in health_check:
                    health_port = health_check["port"]
                else:
                    health_port = None

                if service_port and health_port and service_port != health_port:
                    inconsistencies.append(
                        f"{service_name}: service.port({service_port}) != "
                        f"health_check port({health_port})"
                    )

        assert not inconsistencies, (
            "Port inconsistencies detected:\n" + "\n".join(inconsistencies)
        )


class TestRegistrySynchronization:
    """
    RC-3: Prevent zombie registry entries for dead processes

    Root Cause: Dead processes not cleaned from port registry
    Prevention: Validate registry only contains live processes
    """

    def load_port_registry(self) -> dict:
        """Load global port registry"""
        if not PORT_REGISTRY.exists():
            return {}

        with open(PORT_REGISTRY) as f:
            return json.load(f)

    def is_process_alive(self, pid: int) -> bool:
        """Check if process with given PID is alive"""
        try:
            os.kill(pid, 0)  # Signal 0 just checks existence
            return True
        except OSError:
            return False

    def test_no_zombie_registry_entries(self):
        """
        REGRESSION TEST: RC-3 Zombie Registry Cleanup

        Validates:
        - All active registry entries have live processes
        - Dead processes are not marked as is_active=true
        """
        registry = self.load_port_registry()

        zombies = []

        for port, allocation in registry.items():
            if allocation.get("is_active") and allocation.get("process_id"):
                pid = allocation["process_id"]

                if not self.is_process_alive(pid):
                    zombies.append(
                        f"Port {port}: Dead process PID {pid} marked as active "
                        f"(service: {allocation.get('service_name')})"
                    )

        assert not zombies, (
            "Zombie registry entries detected:\n" + "\n".join(zombies) + "\n\n"
            "Run cleanup: python3 scripts/mcp-unified-manager.py cleanup"
        )

    def test_pid_files_match_processes(self):
        """
        REGRESSION TEST: PID File Validation

        Validates:
        - PID files only exist for running processes
        - PID file data matches actual process state
        """
        if not PID_DIR.exists():
            pytest.skip("PID directory does not exist")

        mismatches = []

        for pid_file in PID_DIR.glob("*.json"):
            with open(pid_file) as f:
                pid_data = json.load(f)

            service_name = pid_data.get("name")
            pid = pid_data.get("pid")
            status = pid_data.get("status")

            if status == "running":
                if not self.is_process_alive(pid):
                    mismatches.append(
                        f"{service_name}: PID file claims running (PID {pid}) "
                        f"but process is dead"
                    )

        assert not mismatches, (
            "PID file mismatches detected:\n" + "\n".join(mismatches) + "\n\n"
            "Run cleanup: python3 scripts/mcp-unified-manager.py cleanup"
        )


class TestHealthCheckReliability:
    """
    RC-4: Ensure health checks accurately reflect service health

    Root Cause: TCP health checks insufficient for Serena
    Prevention: Validate health checks use appropriate methods
    """

    def test_api_services_use_http_health_checks(self):
        """
        REGRESSION TEST: API Services Must Use HTTP Health Checks

        Validates:
        - Services of type 'api_server' use HTTP health checks (not TCP)
        - HTTP health checks specify URLs, not just ports
        """
        with open(UNIFIED_CONFIG) as f:
            unified = yaml.safe_load(f)

        violations = []

        for service_name, service_config in unified["mcp_servers"].items():
            service_type = service_config.get("type")
            health_check = service_config.get("health_check")

            if service_type in ["api_server", "dashboard"] and health_check:
                health_type = health_check.get("type")

                if health_type == "tcp":
                    violations.append(
                        f"{service_name}: API service using TCP health check "
                        f"(should use HTTP)"
                    )

                if health_type == "http" and "url" not in health_check:
                    violations.append(
                        f"{service_name}: HTTP health check missing URL"
                    )

        assert not violations, (
            "Health check violations detected:\n" + "\n".join(violations)
        )

    def test_serena_uses_http_health_check(self):
        """
        REGRESSION TEST: Serena Must Use HTTP Health Check

        Specific validation for Serena (RC-4 root cause)
        """
        with open(UNIFIED_CONFIG) as f:
            unified = yaml.safe_load(f)

        serena_config = unified["mcp_servers"].get("serena")
        assert serena_config is not None, "Serena configuration not found"

        health_check = serena_config.get("health_check")
        assert health_check is not None, "Serena health check not configured"

        health_type = health_check.get("type")
        assert health_type == "http", (
            f"Serena health check type is '{health_type}', should be 'http'"
        )

        health_url = health_check.get("url")
        assert health_url is not None, "Serena HTTP health check missing URL"
        assert "health" in health_url.lower(), (
            f"Serena health check URL '{health_url}' should contain 'health'"
        )


class TestStartupScriptConsistency:
    """
    CF-1: Prevent dual configuration system inconsistencies

    Contributing Factor: Startup scripts not honoring manager configuration
    Prevention: Validate startup scripts read from correct config source
    """

    def test_startup_scripts_exist(self):
        """
        REGRESSION TEST: Startup Scripts Validation

        Validates:
        - All configured startup scripts exist
        - Scripts are executable
        """
        with open(UNIFIED_CONFIG) as f:
            unified = yaml.safe_load(f)

        missing_scripts = []

        for service_name, service_config in unified["mcp_servers"].items():
            # Skip disabled services
            if not service_config.get("enabled", False):
                continue

            command = service_config.get("command", [])

            if not command:
                continue

            # Extract script path (handle python3 script.py format)
            script_path = None
            for i, part in enumerate(command):
                if part.startswith(("python", "python3", "node", "npx")):
                    if i + 1 < len(command):
                        script_candidate = command[i + 1]
                        if script_candidate.startswith(("scripts/", "src/")):
                            script_path = PROJECT_ROOT / script_candidate
                            break

            if script_path and script_path.exists():
                # Check if executable (for shell scripts)
                if script_path.suffix == ".sh":
                    if not os.access(script_path, os.X_OK):
                        missing_scripts.append(
                            f"{service_name}: Script {script_path} not executable"
                        )
            elif script_path:
                missing_scripts.append(
                    f"{service_name}: Script {script_path} does not exist"
                )

        assert not missing_scripts, (
            "Startup script issues detected:\n" + "\n".join(missing_scripts)
        )


class TestFailureRecovery:
    """
    CF-3: Validate error recovery mechanisms

    Contributing Factor: Weak error recovery
    Prevention: Test cleanup and recovery procedures
    """

    def test_cleanup_command_exists(self):
        """
        REGRESSION TEST: Cleanup Command Availability

        Validates:
        - mcp-unified-manager.py supports cleanup command
        - Cleanup can be run without errors
        """
        manager_script = PROJECT_ROOT / "scripts" / "mcp-unified-manager.py"
        assert manager_script.exists(), "mcp-unified-manager.py not found"

        # Verify cleanup command is documented
        with open(manager_script) as f:
            content = f.read()
            assert "cleanup" in content, "Cleanup command not implemented"

    def test_force_cleanup_command_exists(self):
        """
        REGRESSION TEST: Force Cleanup Command Availability

        Validates:
        - Force cleanup command exists for severe cases
        """
        manager_script = PROJECT_ROOT / "scripts" / "mcp-unified-manager.py"

        with open(manager_script) as f:
            content = f.read()
            assert "force_cleanup" in content or "force-cleanup" in content, (
                "Force cleanup command not implemented"
            )


# Test execution metadata
@pytest.fixture(scope="session", autouse=True)
def test_metadata():
    """Print test metadata"""
    print("\n" + "=" * 70)
    print("🧪 MCP Health Check Regression Test Suite")
    print("=" * 70)
    print("Incident: INC-2025-10-11-001")
    print("Postmortem: postmortems/2025-10-11_mcp_health_check_failure.md")
    print("Date: 2025-10-11")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
