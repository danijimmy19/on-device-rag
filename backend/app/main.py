from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import CHROMA_DIR, DATA_ROOT

from .models import (
  ProjectCreate,
  ProjectInfo,
  ProjectsResponse,
  DirectoriesResponse,
  DirectoryInfo,
  IndexDirRequest,
  IndexResponse,
  QueryRequest,
  QueryResponse,
  ModelsResponse,
  IndexJobStartResponse,
  IndexJobStatusResponse,
StorageInfo,
)
from .projects_store import (
  list_projects,
  create_project,
  delete_project as delete_project_store,
)
from .file_scanner import list_directories
from .rag import (
  index_directory,
  query_rag,
  list_ollama_models,
  delete_collection_for_project,
  start_index_job,
  get_index_status,
)

app = FastAPI(title="RAG Directory Backend")

app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_methods=["*"],
  allow_headers=["*"],
)


@app.get("/models", response_model=ModelsResponse)
def get_models():
  models = list_ollama_models()
  return ModelsResponse(models=models)


@app.get("/projects", response_model=ProjectsResponse)
def get_projects():
  ps = list_projects()
  return ProjectsResponse(
    projects=[ProjectInfo(id=p.id, name=p.name) for p in ps]
  )


@app.post("/projects", response_model=ProjectInfo)
def create_project_endpoint(body: ProjectCreate):
  p = create_project(body.name)
  return ProjectInfo(id=p.id, name=p.name)


@app.delete("/projects/{project_id}")
def delete_project_endpoint(project_id: str):
  delete_collection_for_project(project_id)
  delete_project_store(project_id)
  return {"status": "ok"}


@app.get("/directories", response_model=DirectoriesResponse)
def get_directories():
  dirs = list_directories()
  return DirectoriesResponse(
    directories=[DirectoryInfo(name=d) for d in dirs]
  )


@app.post("/index_dir", response_model=IndexResponse)
def index_from_directory(body: IndexDirRequest):
  if not any(p.id == body.project_id for p in list_projects()):
    raise HTTPException(status_code=400, detail="Unknown project_id")

  files_count, chunks_count, used_model = index_directory(
    project_id=body.project_id,
    dir_name=body.directory,
    embedding_model=body.embedding_model,
    reset=body.reset,
  )
  return IndexResponse(
    project_id=body.project_id,
    directory=body.directory,
    files_indexed=files_count,
    chunks_indexed=chunks_count,
    embedding_model=used_model,
  )


@app.post("/query", response_model=QueryResponse)
def query_endpoint(body: QueryRequest):
  if not any(p.id == body.project_id for p in list_projects()):
    raise HTTPException(status_code=400, detail="Unknown project_id")

  chunks, docs, answer = query_rag(
    project_id=body.project_id,
    question=body.question,
    k=body.k,
    top_n=body.top_n,
    embedding_model=body.embedding_model,
    chat_model=body.chat_model,
  )
  return QueryResponse(chunks=chunks, documents=docs, answer=answer)


@app.post("/index_dir/start", response_model=IndexJobStartResponse)
def index_dir_start(body: IndexDirRequest):
    if not any(p.id == body.project_id for p in list_projects()):
        raise HTTPException(status_code=400, detail="Unknown project_id")

    job_id = start_index_job(
        project_id=body.project_id,
        dir_name=body.directory,
        embedding_model=body.embedding_model,
        reset=body.reset,
    )
    return IndexJobStartResponse(job_id=job_id)


@app.get("/index_dir/status/{job_id}", response_model=IndexJobStatusResponse)
def index_dir_status(job_id: str):
    try:
        status = get_index_status(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Job not found")

    return IndexJobStatusResponse(
        job_id=job_id,
        state=status.get("state", "pending"),
        project_id=status.get("project_id", ""),
        directory=status.get("directory", ""),
        files_total=int(status.get("files_total", 0)),
        files_done=int(status.get("files_done", 0)),
        chunks_done=int(status.get("chunks_done", 0)),
        embedding_model=status.get("embedding_model"),
        error=status.get("error"),
    )

@app.get("/storage", response_model=StorageInfo)
def get_storage_info():
    return StorageInfo(
        vector_db_path=str(CHROMA_DIR),
        docs_root=str(DATA_ROOT),
    )
