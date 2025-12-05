import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export type Project = { id: string; name: string };
export type DirectoryInfo = { name: string };

export async function fetchProjects(): Promise<Project[]> {
  const res = await axios.get(`${API_BASE}/projects`);
  return res.data.projects;
}

export async function createProject(name: string): Promise<Project> {
  const res = await axios.post(`${API_BASE}/projects`, { name });
  return res.data;
}

export async function fetchDirectories(): Promise<DirectoryInfo[]> {
  const res = await axios.get(`${API_BASE}/directories`);
  return res.data.directories;
}

export async function fetchModels(): Promise<string[]> {
  const res = await axios.get(`${API_BASE}/models`);
  return res.data.models;
}

export async function indexDirectory(params: {
  projectId: string;
  directory: string;
  embeddingModel?: string | null;
  reset?: boolean;
}) {
  const res = await axios.post(`${API_BASE}/index_dir`, {
    project_id: params.projectId,
    directory: params.directory,
    embedding_model: params.embeddingModel || null,
    reset: params.reset ?? false
  });
  return res.data as {
    project_id: string;
    directory: string;
    files_indexed: number;
    chunks_indexed: number;
    embedding_model: string;
  };
}

export async function queryRag(params: {
  projectId: string;
  question: string;
  k: number;
  top_n: number;
  embedding_model?: string | null;
  chat_model?: string | null;
}) {
  const res = await axios.post(`${API_BASE}/query`, {
    project_id: params.projectId,
    question: params.question,
    k: params.k,
    top_n: params.top_n,
    embedding_model: params.embedding_model || null,
    chat_model: params.chat_model || null
  });
  return res.data as {
    chunks: {
      source: string;
      chunk_index: number;
      score: number;
      text: string;
    }[];
    documents: { doc_id: string; score: number }[];
    answer: string;
  };
}

export async function startIndexJob(params: {
  projectId: string;
  directory: string;
  embeddingModel?: string | null;
  reset?: boolean;
}) {
  const res = await axios.post(`${API_BASE}/index_dir/start`, {
    project_id: params.projectId,
    directory: params.directory,
    embedding_model: params.embeddingModel || null,
    reset: params.reset ?? false
  });
  return res.data as { job_id: string };
}

export type IndexJobStatus = {
  job_id: string;
  state: "pending" | "running" | "done" | "error";
  project_id: string;
  directory: string;
  files_total: number;
  files_done: number;
  chunks_done: number;
  embedding_model?: string | null;
  error?: string | null;
};

export async function fetchIndexJobStatus(jobId: string): Promise<IndexJobStatus> {
  const res = await axios.get(`${API_BASE}/index_dir/status/${jobId}`);
  return res.data;
}

export type StorageInfo = {
  vector_db_path: string;
  docs_root: string;
};

export async function fetchStorageInfo(): Promise<StorageInfo> {
  const res = await axios.get(`${API_BASE}/storage`);
  return res.data;
}
