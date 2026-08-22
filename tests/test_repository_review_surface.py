from __future__ import annotations

import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def tracked_text_files() -> list[Path]:
    suffixes = {".md", ".py", ".json", ".toml", ".yml", ".yaml", ".ipynb", ".example"}
    return [
        path
        for path in PROJECT_ROOT.rglob("*")
        if path.is_file()
        and ".git" not in path.parts
        and ".venv" not in path.parts
        and "__pycache__" not in path.parts
        and path.suffix in suffixes
    ]


def test_notebook_json_is_valid_and_stdlib_oriented() -> None:
    notebook_path = PROJECT_ROOT / "notebooks" / "01_streaming_pipeline_walkthrough.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))

    assert notebook["nbformat"] == 4
    assert notebook["cells"][0]["cell_type"] == "markdown"
    assert "Industrial Fleet Streaming Pipeline Walkthrough" in "".join(
        notebook["cells"][0]["source"]
    )

    code_sources = "\n".join(
        "".join(cell.get("source", []))
        for cell in notebook["cells"]
        if cell.get("cell_type") == "code"
    )
    assert "import pandas" not in code_sources
    assert "import pyspark" not in code_sources
    assert "docker compose up" not in code_sources


def test_readme_relative_links_exist() -> None:
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", readme)
    relative_links = [link for link in links if not link.startswith(("http://", "https://", "#"))]

    assert relative_links
    missing = [link for link in relative_links if not (PROJECT_ROOT / link).exists()]
    assert missing == []


def test_tracked_text_has_no_developer_absolute_paths() -> None:
    offenders: list[Path] = []
    windows_prefix = "C:" + "\\Joao" + "Paulo\\"
    posix_prefix = "C:/" + "Joao" + "Paulo/"
    for path in tracked_text_files():
        content = path.read_text(encoding="utf-8")
        if windows_prefix in content or posix_prefix in content:
            offenders.append(path.relative_to(PROJECT_ROOT))

    assert offenders == []


def test_runtime_modules_do_not_import_cross_domain_packages() -> None:
    runtime_roots = [
        PROJECT_ROOT / "services",
        PROJECT_ROOT / "pipelines",
        PROJECT_ROOT / "scripts",
    ]
    forbidden_imports = [
        "apps.api",
        "services.database",
        "services.alerts",
        "services.copilot",
        "ml.training",
        "ml.inference",
        "ml.monitoring",
    ]

    offenders: list[str] = []
    for root in runtime_roots:
        for path in root.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            for forbidden in forbidden_imports:
                if f"import {forbidden}" in source or f"from {forbidden}" in source:
                    offenders.append(f"{path.relative_to(PROJECT_ROOT)} imports {forbidden}")

    assert offenders == []
