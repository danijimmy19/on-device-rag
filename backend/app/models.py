from pydantic import BaseModel
from typing import List, Optional

from typing import Literal

class IndexJobStartResponse(BaseModel):
    job_id: str


class StorageInfo(BaseModel):
    vector_db_path: str
    docs_root: str


class IndexJobStatusResponse(BaseModel):
    job_id: str
    state: Literal["pending", "running", "done", "error"]
    project_id: str
    directory: str
    files_total: int
    files_done: int
    chunks_done: int
    embedding_model: Optional[str] = None
    error: Optional[str] = None


class ProjectCreate(BaseModel):
  name: str


class ProjectInfo(BaseModel):
  id: str
  name: str


class ProjectsResponse(BaseModel):
  projects: List[ProjectInfo]


class DirectoryInfo(BaseModel):
  name: str


class DirectoriesResponse(BaseModel):
  directories: List[DirectoryInfo]


class IndexDirRequest(BaseModel):
  project_id: str
  directory: str   # relative directory name under DATA_ROOT
  embedding_model: Optional[str] = None
  reset: bool = False


class IndexResponse(BaseModel):
  project_id: str
  directory: str
  files_indexed: int
  chunks_indexed: int
  embedding_model: str


class QueryRequest(BaseModel):
  project_id: str
  question: str
  k: int = 30
  top_n: int = 8
  embedding_model: Optional[str] = None
  chat_model: Optional[str] = None


class ChunkResult(BaseModel):
  source: str
  chunk_index: int
  score: float
  text: str


class DocResult(BaseModel):
  doc_id: str
  score: float


class QueryResponse(BaseModel):
  chunks: List[ChunkResult]
  documents: List[DocResult]
  answer: str


class ModelsResponse(BaseModel):
  models: List[str]
