import json
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

from .config import CHROMA_DIR

PROJECTS_FILE = CHROMA_DIR / "projects.json"


@dataclass
class Project:
  id: str
  name: str


def _load_raw() -> List[Project]:
  if not PROJECTS_FILE.exists():
    return []
  data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
  return [Project(**p) for p in data.get("projects", [])]


def _save_raw(projects: List[Project]) -> None:
  PROJECTS_FILE.parent.mkdir(parents=True, exist_ok=True)
  data = {"projects": [asdict(p) for p in projects]}
  PROJECTS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_projects() -> List[Project]:
  return _load_raw()


def create_project(name: str) -> Project:
  projects = _load_raw()
  pid = uuid.uuid4().hex[:8]
  project = Project(id=pid, name=name)
  projects.append(project)
  _save_raw(projects)
  return project


def delete_project(project_id: str) -> None:
  projects = _load_raw()
  projects = [p for p in projects if p.id != project_id]
  _save_raw(projects)
