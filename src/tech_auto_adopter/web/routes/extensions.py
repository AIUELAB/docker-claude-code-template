"""Extension management API endpoints."""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/extensions", tags=["extensions"])

# Last-Modified追跡システム
_last_modified = {
    "history": datetime.now(),
    "matrix": datetime.now(),
}


def scan_projects(base_path: str = "/Users/admin/Documents/AIUELAB") -> list[dict[str, Any]]:
    """Scan AIUELAB projects for installed extensions and MCP servers."""
    projects = []
    base = Path(base_path)

    if not base.exists():
        return projects

    for project_dir in base.iterdir():
        if not project_dir.is_dir() or project_dir.name.startswith('.'):
            continue

        project_info = {
            "projectPath": str(project_dir),
            "projectName": project_dir.name,
            "stack": [],
            "detectedExtensions": [],
            "mcpServersDetected": [],
            "mcpClientsUsed": [],
            "status": "detected",
            "configFiles": [],
            "lastScanAt": None,
        }

        # Detect stack
        if (project_dir / "package.json").exists():
            project_info["stack"].append("node")
        if (project_dir / "pyproject.toml").exists() or (project_dir / "requirements.txt").exists():
            project_info["stack"].append("python")

        # MCP detection
        mcp_configs = [
            ".cursor/mcp.json",
            "mcp_unified_config.yaml",
            "mcp.json",
        ]

        for config_file in mcp_configs:
            config_path = project_dir / config_file
            if config_path.exists():
                project_info["configFiles"].append(config_file)

        # Check MCP runtime traces
        mcp_pids_dir = project_dir / ".mcp_pids"
        if mcp_pids_dir.exists() and mcp_pids_dir.is_dir():
            for pid_file in mcp_pids_dir.glob("*.json"):
                try:
                    with pid_file.open() as f:
                        json.load(f)  # Validate JSON
                        server_name = pid_file.stem
                        project_info["mcpServersDetected"].append({
                            "name": server_name,
                            "type": "runtime",
                            "path": str(pid_file),
                        })
                except Exception:  # noqa: S110
                    pass

        # Node.js MCP detection
        if "node" in project_info["stack"]:
            package_json_path = project_dir / "package.json"
            try:
                with package_json_path.open() as f:
                    pkg_data = json.load(f)
                    deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}

                    for dep_name, version in deps.items():
                        if dep_name == "@modelcontextprotocol/sdk" or dep_name.startswith("mcp-"):
                            project_info["mcpClientsUsed"].append({
                                "name": dep_name,
                                "version": version,
                                "type": "node",
                            })
            except Exception:  # noqa: S110
                pass

        # Python MCP detection
        if "python" in project_info["stack"]:
            # Check pyproject.toml
            pyproject_path = project_dir / "pyproject.toml"
            if pyproject_path.exists():
                try:
                    with pyproject_path.open() as f:
                        content = f.read()
                        if "modelcontextprotocol" in content:
                            project_info["mcpClientsUsed"].append({
                                "name": "modelcontextprotocol",
                                "type": "python",
                            })
                except Exception:  # noqa: S110
                    pass

            # Check requirements.txt
            requirements_path = project_dir / "requirements.txt"
            if requirements_path.exists():
                try:
                    with requirements_path.open() as f:
                        for line in f:
                            if "modelcontextprotocol" in line:
                                project_info["mcpClientsUsed"].append({
                                    "name": "modelcontextprotocol",
                                    "type": "python",
                                })
                                break
                except Exception:  # noqa: S110
                    pass

        # Check scripts/tools for MCP files
        scripts_dirs = [project_dir / "scripts", project_dir / "tools"]
        for scripts_dir in scripts_dirs:
            if scripts_dir.exists() and scripts_dir.is_dir():
                for script_file in scripts_dir.iterdir():
                    if "mcp" in script_file.name.lower():
                        project_info["mcpServersDetected"].append({
                            "name": script_file.name,
                            "type": "script",
                            "path": str(script_file),
                        })

        # Remove duplicates
        project_info["mcpServersDetected"] = list({json.dumps(s, sort_keys=True): s for s in project_info["mcpServersDetected"]}.values())
        project_info["mcpClientsUsed"] = list({json.dumps(c, sort_keys=True): c for c in project_info["mcpClientsUsed"]}.values())

        projects.append(project_info)

    return projects


@router.get("/matrix")
async def get_project_matrix(
    sort_by: str = "project_name",
    order: str = "asc",
) -> dict[str, Any]:
    """Get project extension matrix with MCP detection and sorting.

    Args:
        sort_by: Sort field (project_name/mcp_count/stack)
        order: Sort order (asc/desc)
    """
    base_path = os.getenv("AIUELAB_SCAN_PATH", "/Users/admin/Documents/AIUELAB")
    projects = scan_projects(base_path)

    # Apply sorting
    reverse = order == "desc"
    if sort_by == "project_name":
        projects.sort(key=lambda x: x.get("projectName", ""), reverse=reverse)
    elif sort_by == "mcp_count":
        projects.sort(
            key=lambda x: len(x.get("mcpServersDetected", [])) + len(x.get("mcpClientsUsed", [])),
            reverse=reverse,
        )
    elif sort_by == "stack":
        projects.sort(key=lambda x: len(x.get("stack", [])), reverse=reverse)

    return {"projects": projects, "total": len(projects)}


def parse_adoption_history_jsonl(jsonl_path: Path) -> list[dict[str, Any]]:
    """Parse JSONL adoption history file."""
    history = []
    try:
        with jsonl_path.open() as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    history.append({
                        "timestamp": record.get("timestamp"),
                        "url": record.get("url", ""),
                        "title": record.get("title", ""),
                        "site": record.get("site", "unknown"),
                        "score": record.get("score", 0.0),
                        "github_issue": record.get("github_issue"),
                        "status": record.get("status", "adopted"),
                    })
                except json.JSONDecodeError:
                    continue
    except Exception:  # noqa: S110
        pass
    return history


def parse_legacy_adoption_urls(json_path: Path) -> list[dict[str, Any]]:
    """Parse legacy auto_adopted_urls.json format."""
    try:
        with json_path.open() as f:
            data = json.load(f)
            return [
                {
                    "timestamp": None,
                    "url": url,
                    "title": url.split("/")[-1] if "/" in url else url,
                    "site": "unknown",
                    "score": 0.0,
                    "github_issue": None,
                    "status": "adopted",
                }
                for url in (data if isinstance(data, list) else [])
            ]
    except Exception:
        return []


@router.get("/history")
async def get_adoption_history(
    site: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    sort_by: str = "timestamp",
    order: str = "desc",
    page: int = 1,
    per_page: int = 10,
) -> dict[str, Any]:
    """Get adoption history with filtering, sorting, and pagination.

    Args:
        site: Filter by site (openai/anthropic)
        min_score: Minimum score threshold
        max_score: Maximum score threshold
        sort_by: Sort field (timestamp/score/site)
        order: Sort order (asc/desc)
        page: Page number (1-indexed)
        per_page: Items per page (10/20/50)
    """
    # Primary: adoption_history.jsonl
    jsonl_file = Path(".tech_cache/adoption_history.jsonl")
    history = []

    if jsonl_file.exists():
        history = parse_adoption_history_jsonl(jsonl_file)
    elif (legacy_file := Path(".tech_cache/auto_adopted_urls.json")).exists():
        # Fallback: auto_adopted_urls.json
        history = parse_legacy_adoption_urls(legacy_file)

    if not history:
        return {"history": [], "total": 0}

    # Apply filters
    if site:
        history = [item for item in history if item["site"] == site]
    if min_score is not None:
        history = [item for item in history if item["score"] >= min_score]
    if max_score is not None:
        history = [item for item in history if item["score"] <= max_score]

    # Apply sorting
    reverse = order == "desc"
    if sort_by == "timestamp":
        history.sort(key=lambda x: x.get("timestamp") or "", reverse=reverse)
    elif sort_by == "score":
        history.sort(key=lambda x: x.get("score", 0), reverse=reverse)
    elif sort_by == "site":
        history.sort(key=lambda x: x.get("site", ""), reverse=reverse)

    # Apply pagination
    total_items = len(history)
    total_pages = (total_items + per_page - 1) // per_page if total_items > 0 else 1
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_history = history[start_idx:end_idx]

    return {
        "history": paginated_history,
        "total": total_items,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_previous": page > 1,
    }


@router.post("/matrix/rescan")
async def rescan_project_matrix() -> dict[str, Any]:
    """Rescan all projects and return updated matrix.

    This endpoint triggers a fresh scan of all projects in AIUELAB_SCAN_PATH
    and returns the updated project matrix with latest MCP detection.

    Returns:
        dict: Updated project matrix with scan timestamp
    """
    import time

    scan_start = time.time()
    base_path = os.getenv("AIUELAB_SCAN_PATH", "/Users/admin/Documents/AIUELAB")
    projects = scan_projects(base_path)

    scan_duration = time.time() - scan_start

    # 更新時刻を記録
    _last_modified["matrix"] = datetime.now()

    return {
        "projects": projects,
        "total": len(projects),
        "scan_completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "scan_duration_seconds": round(scan_duration, 2),
    }


@router.get("/last-modified")
async def get_last_modified() -> dict[str, str]:
    """Get last modified timestamps for extensions data.

    Returns:
        dict: Last modified timestamps in ISO format
    """
    return {
        "history": _last_modified["history"].isoformat(),
        "matrix": _last_modified["matrix"].isoformat(),
    }
