from pathlib import Path
from typing import List, Tuple

from pypdf import PdfReader
from docx import Document

from .config import DATA_ROOT, MAX_CHARS_PER_CHUNK, MIN_CHARS_PER_CHUNK

SUPPORTED_EXTS = {".pdf", ".md", ".docx"}


def list_directories() -> List[str]:
  """
  Return names of immediate subdirectories under DATA_ROOT.
  """
  if not DATA_ROOT.exists():
    return []
  return [
    p.name
    for p in DATA_ROOT.iterdir()
    if p.is_dir()
  ]


def resolve_directory(name: str) -> Path:
  """
  Resolve a directory name under DATA_ROOT safely.
  """
  p = (DATA_ROOT / name).resolve()
  if not str(p).startswith(str(DATA_ROOT)):
    raise ValueError("Invalid directory path")
  return p


def scan_directory(dir_name: str) -> List[Path]:
  """
  Return all supported files under given directory (recursive).
  """
  root = resolve_directory(dir_name)
  if not root.exists():
    return []
  files: List[Path] = []
  for p in root.rglob("*"):
    if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
      files.append(p)
  return files


def path_to_text(path: Path) -> str:
  ext = path.suffix.lower()
  if ext == ".md":
    return path.read_text(encoding="utf-8", errors="ignore")
  elif ext == ".pdf":
    reader = PdfReader(str(path))
    texts = []
    for page in reader.pages:
      txt = page.extract_text() or ""
      texts.append(txt)
    return "\n\n".join(texts)
  elif ext == ".docx":
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs)
  else:
    raise ValueError(f"Unsupported ext: {ext}")


def chunk_text(text: str) -> List[str]:
  paras = [p.strip() for p in text.split("\n\n") if p.strip()]
  chunks: List[str] = []
  current = ""

  for p in paras:
    if len(current) + len(p) + 2 > MAX_CHARS_PER_CHUNK:
      if len(current) >= MIN_CHARS_PER_CHUNK:
        chunks.append(current.strip())
        current = ""
    if len(p) > MAX_CHARS_PER_CHUNK:
      start = 0
      while start < len(p):
        end = start + MAX_CHARS_PER_CHUNK
        chunks.append(p[start:end])
        start = end
    else:
      current += p + "\n\n"

  if current.strip():
    chunks.append(current.strip())

  return chunks
