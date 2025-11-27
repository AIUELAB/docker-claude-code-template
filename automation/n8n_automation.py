#!/usr/bin/env python3
"""
N8n Automation Integration for Claude Code
N8nワークフロー自動化システム
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
import aiohttp
from loguru import logger

from src.cache_manager import get_cache_manager
from src.superclaude_project_config import get_config_manager


class N8nAutomation:
    """N8n workflow automation manager"""
    
    def __init__(self):
        self.n8n_url = os.environ.get("N8N_URL", "http://localhost:5678")
        self.n8n_api_key = os.environ.get("N8N_API_KEY", "")
        self.webhook_url = os.environ.get("N8N_WEBHOOK_URL", "")
        self.cache_manager = get_cache_manager()
        self.config_manager = get_config_manager()
        
        # Workflow templates
        self.workflow_templates = {
            "code_review": "wf_001",
            "test_runner": "wf_002", 
            "deploy_check": "wf_003",
            "security_scan": "wf_004",
            "performance_test": "wf_005",
            "documentation": "wf_006",
            "issue_triage": "wf_007",
            "pr_automation": "wf_008"
        }
    
    async def trigger_workflow(self, workflow_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger an N8n workflow"""
        workflow_id = self.workflow_templates.get(workflow_type)
        if not workflow_id:
            logger.error(f"Unknown workflow type: {workflow_type}")
            return {"error": f"Unknown workflow type: {workflow_type}"}
        
        # Check cache first
        cache_key = f"n8n_result_{workflow_type}_{hash(str(payload))}"
        cached = await self.cache_manager.get(cache_key)
        if cached:
            logger.info(f"Using cached result for {workflow_type}")
            return cached
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"Bearer {self.n8n_api_key}",
                    "Content-Type": "application/json"
                }
                
                # Trigger via webhook
                webhook_endpoint = f"{self.webhook_url}/{workflow_id}"
                async with session.post(webhook_endpoint, json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        # Cache successful results
                        await self.cache_manager.set(cache_key, result, ttl=3600)
                        logger.info(f"Workflow {workflow_type} triggered successfully")
                        return result
                    else:
                        error = await resp.text()
                        logger.error(f"Failed to trigger workflow: {error}")
                        return {"error": error}
                        
        except Exception as e:
            logger.error(f"Error triggering workflow: {e}")
            return {"error": str(e)}
    
    async def code_review_automation(self, file_path: str, changes: str) -> Dict[str, Any]:
        """Automated code review via N8n"""
        payload = {
            "action": "code_review",
            "file": file_path,
            "changes": changes,
            "project_type": self.config_manager.get_project_type(),
            "timestamp": asyncio.get_event_loop().time()
        }
        
        result = await self.trigger_workflow("code_review", payload)
        
        # Format review results
        if "suggestions" in result:
            formatted = {
                "file": file_path,
                "severity": result.get("severity", "info"),
                "suggestions": result["suggestions"],
                "auto_fix_available": result.get("auto_fix", False)
            }
            return formatted
        return result
    
    async def test_automation(self, test_suite: str = "all") -> Dict[str, Any]:
        """Automated test execution via N8n"""
        payload = {
            "action": "run_tests",
            "suite": test_suite,
            "parallel": True,
            "coverage": True
        }
        
        result = await self.trigger_workflow("test_runner", payload)
        
        # Parse test results
        if "results" in result:
            summary = {
                "passed": result["results"].get("passed", 0),
                "failed": result["results"].get("failed", 0),
                "skipped": result["results"].get("skipped", 0),
                "coverage": result["results"].get("coverage", "0%"),
                "duration": result["results"].get("duration", "0s")
            }
            
            # Alert on failures
            if summary["failed"] > 0:
                await self._send_alert("test_failure", summary)
            
            return summary
        return result
    
    async def deploy_readiness_check(self) -> Dict[str, Any]:
        """Check if project is ready for deployment"""
        checks = {
            "tests_passing": False,
            "lint_clean": False,
            "security_scan": False,
            "performance_ok": False,
            "documentation": False
        }
        
        # Run all checks in parallel
        tasks = [
            self.trigger_workflow("deploy_check", {"check": "tests"}),
            self.trigger_workflow("deploy_check", {"check": "lint"}),
            self.trigger_workflow("security_scan", {}),
            self.trigger_workflow("performance_test", {}),
            self.trigger_workflow("documentation", {"check": "completeness"})
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for i, result in enumerate(results):
            if isinstance(result, dict) and not result.get("error"):
                if i == 0:
                    checks["tests_passing"] = result.get("status") == "pass"
                elif i == 1:
                    checks["lint_clean"] = result.get("status") == "clean"
                elif i == 2:
                    checks["security_scan"] = result.get("vulnerabilities", 1) == 0
                elif i == 3:
                    checks["performance_ok"] = result.get("status") == "acceptable"
                elif i == 4:
                    checks["documentation"] = result.get("coverage", 0) > 80
        
        # Overall readiness
        ready = all(checks.values())
        
        return {
            "ready": ready,
            "checks": checks,
            "recommendation": "Deploy" if ready else "Fix issues first"
        }
    
    async def issue_triage(self, issue_data: Dict[str, Any]) -> Dict[str, Any]:
        """Automatically triage GitHub issues"""
        payload = {
            "action": "triage",
            "title": issue_data.get("title"),
            "body": issue_data.get("body"),
            "labels": issue_data.get("labels", [])
        }
        
        result = await self.trigger_workflow("issue_triage", payload)
        
        # Apply suggested labels and priority
        if "suggestions" in result:
            return {
                "priority": result["suggestions"].get("priority", "P3"),
                "labels": result["suggestions"].get("labels", []),
                "assignee": result["suggestions"].get("assignee"),
                "milestone": result["suggestions"].get("milestone")
            }
        return result
    
    async def pr_automation(self, pr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Automate PR workflows"""
        payload = {
            "action": "pr_review",
            "pr_number": pr_data.get("number"),
            "changes": pr_data.get("changes"),
            "files": pr_data.get("files", [])
        }
        
        result = await self.trigger_workflow("pr_automation", payload)
        
        # Process automation results
        if "actions" in result:
            actions_taken = []
            for action in result["actions"]:
                if action["type"] == "label":
                    actions_taken.append(f"Added label: {action['value']}")
                elif action["type"] == "comment":
                    actions_taken.append(f"Posted review comment")
                elif action["type"] == "approve":
                    actions_taken.append("Auto-approved (meets criteria)")
            
            return {
                "automated": True,
                "actions": actions_taken,
                "needs_human_review": result.get("needs_human_review", False)
            }
        return result
    
    async def _send_alert(self, alert_type: str, data: Dict[str, Any]) -> None:
        """Send alerts via N8n"""
        alert_payload = {
            "type": alert_type,
            "data": data,
            "severity": "high" if alert_type in ["test_failure", "security_issue"] else "medium",
            "timestamp": asyncio.get_event_loop().time()
        }
        
        await self.trigger_workflow("alert", alert_payload)
    
    async def create_custom_workflow(self, name: str, steps: List[Dict[str, Any]]) -> str:
        """Create a custom N8n workflow programmatically"""
        workflow_definition = {
            "name": name,
            "nodes": [],
            "connections": {},
            "settings": {
                "executionOrder": "v1"
            }
        }
        
        # Build nodes from steps
        for i, step in enumerate(steps):
            node = {
                "id": f"node_{i}",
                "name": step.get("name", f"Step {i+1}"),
                "type": step.get("type", "n8n-nodes-base.function"),
                "parameters": step.get("parameters", {}),
                "position": [250 * i, 300]
            }
            workflow_definition["nodes"].append(node)
            
            # Create connections
            if i > 0:
                prev_id = f"node_{i-1}"
                curr_id = f"node_{i}"
                if prev_id not in workflow_definition["connections"]:
                    workflow_definition["connections"][prev_id] = {"main": [[]]}
                workflow_definition["connections"][prev_id]["main"][0].append({
                    "node": curr_id,
                    "type": "main",
                    "index": 0
                })
        
        # Save workflow
        workflow_file = Path(f"automation/workflows/{name}.json")
        workflow_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(workflow_file, "w") as f:
            json.dump(workflow_definition, f, indent=2)
        
        logger.info(f"Created custom workflow: {name}")
        return str(workflow_file)


# Singleton instance
_n8n_automation: Optional[N8nAutomation] = None


def get_n8n_automation() -> N8nAutomation:
    """Get singleton N8n automation instance"""
    global _n8n_automation
    if _n8n_automation is None:
        _n8n_automation = N8nAutomation()
    return _n8n_automation


async def main():
    """Test N8n automation"""
    automation = get_n8n_automation()
    
    # Test deployment readiness
    readiness = await automation.deploy_readiness_check()
    print("Deployment Readiness:", json.dumps(readiness, indent=2))
    
    # Create a custom workflow
    custom_steps = [
        {
            "name": "Fetch Data",
            "type": "n8n-nodes-base.httpRequest",
            "parameters": {"url": "https://api.example.com/data"}
        },
        {
            "name": "Process",
            "type": "n8n-nodes-base.function",
            "parameters": {"functionCode": "return items;"}
        },
        {
            "name": "Save",
            "type": "n8n-nodes-base.mongodb",
            "parameters": {"operation": "insert"}
        }
    ]
    
    workflow_path = await automation.create_custom_workflow(
        "data_pipeline",
        custom_steps
    )
    print(f"Created workflow: {workflow_path}")


if __name__ == "__main__":
    asyncio.run(main())