from typing import List, Dict, Optional, Tuple
import os
import requests

import chromadb
from chromadb.config import Settings
from sentence_transformers import CrossEncoder

import threading
import uuid
from typing import Any

index_jobs: Dict[str, Dict[str, Any]] = {}
index_jobs_lock = threading.Lock()


from .config import (
  OLLAMA_URL,
  CHROMA_DIR,
  DEFAULT_EMBED_MODEL,
  DEFAULT_CHAT_MODEL,
  COLLECTION_PREFIX,
)
from .file_scanner import scan_directory, path_to_text, chunk_text

_chroma_client: Optional[chromadb.Client] = None
_reranker: Optional[CrossEncoder] = None
_last_embedding_model: Dict[str, str] = {}  # per-project


def get_chroma_client() -> chromadb.Client:
  global _chroma_client
  if _chroma_client is None:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    _chroma_client = chromadb.Client(
      Settings(
        persist_directory=str(CHROMA_DIR),
        anonymized_telemetry=False,
      )
    )
  return _chroma_client


def collection_name_for_project(project_id: str) -> str:
  return f"{COLLECTION_PREFIX}{project_id}"


def get_collection(project_id: str):
  client = get_chroma_client()
  name = collection_name_for_project(project_id)
  try:
    return client.get_collection(name)
  except Exception:
    return client.create_collection(name)


def delete_collection_for_project(project_id: str):
  client = get_chroma_client()
  name = collection_name_for_project(project_id)
  try:
    client.delete_collection(name)
  except Exception:
    pass


def get_reranker() -> CrossEncoder:
  global _reranker
  if _reranker is None:
    _reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
  return _reranker


def list_ollama_models() -> List[str]:
  resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=30)
  resp.raise_for_status()
  data = resp.json()
  models = data.get("models", [])
  return [m["name"] for m in models]


def get_embedding(text: str, model_name: Optional[str] = None) -> List[float]:
  model = model_name or DEFAULT_EMBED_MODEL
  resp = requests.post(
    f"{OLLAMA_URL}/api/embeddings",
    json={"model": model, "prompt": text},
    timeout=300,
  )
  resp.raise_for_status()
  return resp.json()["embedding"]


# def ask_llm(question: str, context: str, model_name: Optional[str] = None) -> str:
#   model = model_name or DEFAULT_CHAT_MODEL
#   resp = requests.post(
#     f"{OLLAMA_URL}/api/chat",
#     json={
#       "model": model,
#       "messages": [
#         {
#           "role": "system",
#           "content": (
#             "You are a helpful research assistant. "
#             "Use only the provided context. If unsure, say you don't know."
#           ),
#         },
#         {
#           "role": "user",
#           "content": f"Context:\n{context}\n\nQuestion: {question}",
#         },
#       ],
#     },
#     timeout=300,
#   )
#   resp.raise_for_status()
#   return resp.json()["message"]["content"]

def ask_llm(question: str, context: str, model_name: Optional[str] = None) -> str:
    model = model_name or DEFAULT_CHAT_MODEL
    resp = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful research assistant. "
                        "Use only the provided context. If unsure, say you don't know."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {question}",
                },
            ],
            # 👇 VERY IMPORTANT: disable streaming so we get a single JSON object
            "stream": False,
        },
        timeout=300,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["message"]["content"]

from .file_scanner import scan_directory, path_to_text, chunk_text

# def index_directory(
#     project_id: str,
#     dir_name: str,
#     embedding_model: Optional[str] = None,
#     reset: bool = False,
#     job_id: Optional[str] = None,
# ) -> Tuple[int, int, str]:
#     """
#     Index all supported files under a directory for a given project.
#     If job_id is provided, progress will be tracked in index_jobs[job_id].
#     """
#     used_model = embedding_model or DEFAULT_EMBED_MODEL
#     _last_embedding_model[project_id] = used_model
#
#     client = get_chroma_client()
#
#     if reset:
#         delete_collection_for_project(project_id)
#
#     collection = get_collection(project_id)
#
#     files = scan_directory(dir_name)
#
#     total_files = len(files)
#     total_chunks = 0
#
#     if job_id:
#         _set_job(job_id, {
#             "state": "running",
#             "files_total": total_files,
#             "files_done": 0,
#             "chunks_done": 0,
#             "error": None,
#             "project_id": project_id,
#             "directory": dir_name,
#         })
#
#     ids: List[str] = []
#     docs: List[str] = []
#     metas: List[Dict] = []
#     embs: List[List[float]] = []
#
#     batch_size = 32
#
#     files_done = 0
#
#     for path in files:
#         filename = path.name
#
#         if not reset:
#             try:
#                 collection.delete(where={"doc_id": filename})
#             except Exception:
#                 pass
#
#         text = path_to_text(path)
#         chunks = chunk_text(text)
#         if not chunks:
#             files_done += 1
#             if job_id:
#                 _set_job(job_id, {"files_done": files_done})
#             continue
#
#         for idx, chunk in enumerate(chunks):
#             id_ = f"{filename}-{idx}"
#             ids.append(id_)
#             docs.append(chunk)
#             metas.append(
#                 {
#                     "source": filename,
#                     "doc_id": filename,
#                     "chunk_index": idx,
#                 }
#             )
#             embs.append(get_embedding(chunk, used_model))
#             total_chunks += 1
#
#             if len(ids) >= batch_size:
#                 collection.upsert(
#                     ids=ids,
#                     documents=docs,
#                     metadatas=metas,
#                     embeddings=embs,
#                 )
#                 ids, docs, metas, embs = [], [], [], []
#
#             if job_id:
#                 _set_job(job_id, {"chunks_done": total_chunks})
#
#         files_done += 1
#         if job_id:
#             _set_job(job_id, {"files_done": files_done})
#
#     if ids:
#         collection.upsert(
#             ids=ids,
#             documents=docs,
#             metadatas=metas,
#             embeddings=embs,
#         )
#
#     client.persist()
#
#     if job_id:
#         _set_job(job_id, {
#             "state": "done",
#             "files_total": total_files,
#             "files_done": files_done,
#             "chunks_done": total_chunks,
#             "embedding_model": used_model,
#         })
#
#     return total_files, total_chunks, used_model


def index_directory(
    project_id: str,
    dir_name: str,
    embedding_model: Optional[str] = None,
    reset: bool = False,
    job_id: Optional[str] = None,
) -> Tuple[int, int, str]:
    """
    Index all supported files under a directory for a given project.
    If job_id is provided, progress will be tracked in index_jobs[job_id].
    """
    used_model = embedding_model or DEFAULT_EMBED_MODEL
    _last_embedding_model[project_id] = used_model

    # no need to keep a client variable here just for persist()
    get_chroma_client()  # ensures CHROMA_DIR exists and client is initialized

    if reset:
        delete_collection_for_project(project_id)

    collection = get_collection(project_id)

    files = scan_directory(dir_name)

    total_files = len(files)
    total_chunks = 0

    if job_id:
        _set_job(job_id, {
            "state": "running",
            "files_total": total_files,
            "files_done": 0,
            "chunks_done": 0,
            "error": None,
            "project_id": project_id,
            "directory": dir_name,
        })

    ids: List[str] = []
    docs: List[str] = []
    metas: List[Dict] = []
    embs: List[List[float]] = []

    batch_size = 32
    files_done = 0

    for path in files:
        filename = path.name

        if not reset:
            try:
                collection.delete(where={"doc_id": filename})
            except Exception:
                pass

        text = path_to_text(path)
        chunks = chunk_text(text)
        if not chunks:
            files_done += 1
            if job_id:
                _set_job(job_id, {"files_done": files_done})
            continue

        for idx, chunk in enumerate(chunks):
            id_ = f"{filename}-{idx}"
            ids.append(id_)
            docs.append(chunk)
            metas.append(
                {
                    "source": filename,
                    "doc_id": filename,
                    "chunk_index": idx,
                }
            )
            embs.append(get_embedding(chunk, used_model))
            total_chunks += 1

            if len(ids) >= batch_size:
                collection.upsert(
                    ids=ids,
                    documents=docs,
                    metadatas=metas,
                    embeddings=embs,
                )
                ids, docs, metas, embs = [], [], [], []

            if job_id:
                _set_job(job_id, {"chunks_done": total_chunks})

        files_done += 1
        if job_id:
            _set_job(job_id, {"files_done": files_done})

    if ids:
        collection.upsert(
            ids=ids,
            documents=docs,
            metadatas=metas,
            embeddings=embs,
        )

    if job_id:
        _set_job(job_id, {
            "state": "done",
            "files_total": total_files,
            "files_done": files_done,
            "chunks_done": total_chunks,
            "embedding_model": used_model,
        })

    return total_files, total_chunks, used_model



def query_rag(
  project_id: str,
  question: str,
  k: int = 30,
  top_n: int = 8,
  embedding_model: Optional[str] = None,
  chat_model: Optional[str] = None,
):
  collection = get_collection(project_id)

  used_embed_model = (
    embedding_model
    or _last_embedding_model.get(project_id)
    or DEFAULT_EMBED_MODEL
  )
  q_emb = get_embedding(question, used_embed_model)

  results = collection.query(
    query_embeddings=[q_emb],
    n_results=k,
    include=["documents", "metadatas"],
  )

  docs = results.get("documents", [[]])[0]
  metas = results.get("metadatas", [[]])[0]
  if not docs:
    return [], [], "No results found."

  candidates = [{"text": d, "meta": m} for d, m in zip(docs, metas)]

  reranker = get_reranker()
  pairs = [(question, c["text"]) for c in candidates]
  scores = reranker.predict(pairs)

  for c, s in zip(candidates, scores):
    c["score"] = float(s)

  reranked = sorted(candidates, key=lambda x: x["score"], reverse=True)[:top_n]

  doc_scores: Dict[str, float] = {}
  for c in reranked:
    doc_id = c["meta"]["doc_id"]
    doc_scores[doc_id] = max(doc_scores.get(doc_id, 0.0), c["score"])

  context = "\n\n".join(c["text"] for c in reranked)
  answer = ask_llm(question, context, chat_model)

  chunk_results = [
    {
      "source": c["meta"]["source"],
      "chunk_index": c["meta"]["chunk_index"],
      "score": c["score"],
      "text": c["text"],
    }
    for c in reranked
  ]
  doc_results = [
    {"doc_id": d, "score": s}
    for d, s in sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
  ]
  return chunk_results, doc_results, answer


def _set_job(job_id: str, data: Dict[str, Any]) -> None:
    with index_jobs_lock:
        index_jobs[job_id] = {**index_jobs.get(job_id, {}), **data}


def get_index_status(job_id: str) -> Dict[str, Any]:
    with index_jobs_lock:
        job = index_jobs.get(job_id)
        if not job:
            raise KeyError("job not found")
        return job

def start_index_job(
    project_id: str,
    dir_name: str,
    embedding_model: Optional[str] = None,
    reset: bool = False,
) -> str:
    job_id = uuid.uuid4().hex

    # initial state
    _set_job(job_id, {
        "state": "pending",
        "files_total": 0,
        "files_done": 0,
        "chunks_done": 0,
        "error": None,
        "project_id": project_id,
        "directory": dir_name,
    })

    def run():
        try:
            index_directory(
                project_id=project_id,
                dir_name=dir_name,
                embedding_model=embedding_model,
                reset=reset,
                job_id=job_id,
            )
        except Exception as e:
            _set_job(job_id, {
                "state": "error",
                "error": str(e),
            })

    t = threading.Thread(target=run, daemon=True)
    t.start()

    return job_id

