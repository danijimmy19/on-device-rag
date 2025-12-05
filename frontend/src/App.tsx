import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  fetchProjects,
  createProject,
  fetchDirectories,
  fetchModels,
  startIndexJob,
  fetchIndexJobStatus,
  queryRag,
  fetchStorageInfo,
  type Project,
  type DirectoryInfo,
  type IndexJobStatus,
  type StorageInfo
} from "./lib/api";

type Chunk = {
  source: string;
  chunk_index: number;
  score: number;
  text: string;
};

type Doc = { doc_id: string; score: number };

function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(
    null
  );

  const [storageInfo, setStorageInfo] = useState<StorageInfo | null>(null);

  const [directories, setDirectories] = useState<DirectoryInfo[]>([]);
  const [selectedDir, setSelectedDir] = useState<string | null>(null);

  const [models, setModels] = useState<string[]>([]);
  const [embeddingModel, setEmbeddingModel] = useState<string | null>(null);
  const [chatModel, setChatModel] = useState<string | null>(null);

  const [isIndexing, setIsIndexing] = useState(false);
  const [indexInfo, setIndexInfo] = useState<{
    projectId: string;
    dir: string;
    files: number;
    chunks: number;
    embedModel: string;
  } | null>(null);
  const [resetIndex, setResetIndex] = useState(false);

  const [indexJobId, setIndexJobId] = useState<string | null>(null);
  const [indexStatus, setIndexStatus] = useState<IndexJobStatus | null>(null);

  const [question, setQuestion] = useState("");
  const [isQuerying, setIsQuerying] = useState(false);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchProjects()
      .then((ps) => {
        setProjects(ps);
        if (ps.length > 0) setSelectedProjectId(ps[0].id);
      })
      .catch(() => setProjects([]));

    fetchDirectories()
      .then(setDirectories)
      .catch(() => setDirectories([]));

    fetchModels()
      .then(setModels)
      .catch(() => setModels([]));

    fetchStorageInfo()
      .then(setStorageInfo)
      .catch(() => setStorageInfo(null));
  }, []);

  const handleCreateProject = async () => {
    const name = prompt("New project name?");
    if (!name) return;
    try {
      const p = await createProject(name);
      const updated = [...projects, p];
      setProjects(updated);
      setSelectedProjectId(p.id);
    } catch (e: any) {
      setError(e?.message || "Failed to create project.");
    }
  };

  const handleIndex = async () => {
    if (!selectedProjectId) {
      setError("Create or select a project first.");
      return;
    }
    if (!selectedDir) {
      setError("Select a directory to index.");
      return;
    }
    setError(null);
    setIsIndexing(true);
    setIndexInfo(null);
    setChunks([]);
    setDocs([]);
    setAnswer("");
    setIndexStatus(null);
    setIndexJobId(null);

    try {
      const { job_id } = await startIndexJob({
        projectId: selectedProjectId,
        directory: selectedDir,
        embeddingModel,
        reset: resetIndex
      });
      setIndexJobId(job_id);
      setIndexStatus({
        job_id,
        state: "pending",
        project_id: selectedProjectId,
        directory: selectedDir,
        files_total: 0,
        files_done: 0,
        chunks_done: 0,
        embedding_model: embeddingModel || null,
        error: null
      });
    } catch (e: any) {
      setError(e?.message || "Failed to start indexing.");
      setIsIndexing(false);
    }
  };

  useEffect(() => {
    if (!indexJobId) return;

    let cancelled = false;

    const poll = async () => {
      try {
        const status = await fetchIndexJobStatus(indexJobId);
        if (cancelled) return;

        setIndexStatus(status);

        if (status.state === "done" || status.state === "error") {
          setIsIndexing(false);
          setIndexInfo({
            projectId: status.project_id,
            dir: status.directory,
            files: status.files_total,
            chunks: status.chunks_done,
            embedModel: status.embedding_model || ""
          });
          if (status.state === "error" && status.error) {
            setError(status.error);
          }
          return; // stop polling
        }

        // keep polling
        setTimeout(poll, 1000);
      } catch (err: any) {
        if (!cancelled) {
          setError(err?.message || "Failed to check index status.");
          setIsIndexing(false);
        }
      }
    };

    poll();

    return () => {
      cancelled = true;
    };
  }, [indexJobId]);

  const handleQuery = async () => {
    if (!selectedProjectId) {
      setError("Create or select a project first.");
      return;
    }
    if (!question.trim()) {
      setError("Enter a question.");
      return;
    }
    setError(null);
    setIsQuerying(true);
    setChunks([]);
    setDocs([]);
    setAnswer("");

    try {
      const res = await queryRag({
        projectId: selectedProjectId,
        question,
        k: 40,
        top_n: 8,
        embedding_model: embeddingModel,
        chat_model: chatModel
      });
      setChunks(res.chunks);
      setDocs(res.documents);
      setAnswer(res.answer);
    } catch (e: any) {
      setError(e?.message || "Query failed.");
    } finally {
      setIsQuerying(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="max-w-5xl mx-auto px-4 py-8">
        {/* Header */}
        <motion.header
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8 flex flex-col md:flex-row md:items-center md:justify-between gap-3"
        >
          <div>
            <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
              📂 On-Device RAG Indexing & Query Assistant
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              Point to a folder of PDFs / DOCX / Markdown, choose a project, and
              ask questions using your own documents.
            </p>
          </div>
          <div className="flex flex-col items-end gap-2">
            <motion.div
              className="px-3 py-1 rounded-full bg-white border text-xs text-slate-600 shadow-sm"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
            >
              Ollama · Chroma · FastAPI · React
            </motion.div>

            {storageInfo && (
              <div className="text-[11px] text-slate-500 text-right leading-tight">
                <div>
                  <span className="font-semibold">Vector DB:</span>{" "}
                  <span className="font-mono">{storageInfo.vector_db_path}</span>
                </div>
                <div>
                  <span className="font-semibold">Docs root:</span>{" "}
                  <span className="font-mono">{storageInfo.docs_root}</span>
                </div>
              </div>
            )}

            <div className="flex items-center gap-2">
              <select
                className="rounded-xl border bg-white px-3 py-1 text-xs"
                value={selectedProjectId ?? ""}
                onChange={(e) =>
                  setSelectedProjectId(e.target.value || null)
                }
              >
                {projects.length === 0 && (
                  <option value="">No projects</option>
                )}
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
              <button
                className="text-xs px-2 py-1 rounded-lg border bg-white hover:bg-slate-100"
                onClick={handleCreateProject}
              >
                + Project
              </button>
            </div>
          </div>
        </motion.header>

        {error && (
          <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Layout */}
        <div className="grid gap-6 md:grid-cols-[2fr,1.3fr]">
          {/* Left: directory + models + query */}
          <div className="space-y-6">
            {/* Directory & indexing */}
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-2xl bg-white border shadow-sm p-4 md:p-5"
            >
              <h2 className="text-sm font-semibold text-slate-700 mb-3">
                1. Choose directory & index
              </h2>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-500 mb-1">
                    Directory (under mapped docs root)
                  </label>
                  <select
                    className="w-full rounded-xl border bg-slate-50 px-3 py-2 text-xs"
                    value={selectedDir ?? ""}
                    onChange={(e) =>
                      setSelectedDir(e.target.value || null)
                    }
                  >
                    <option value="">Select a directory</option>
                    {directories.map((d) => (
                      <option key={d.name} value={d.name}>
                        {d.name}
                      </option>
                    ))}
                  </select>
                  <p className="text-[11px] text-slate-500 mt-1">
                    Put your files into <code>user_docs/&lt;dir_name&gt;</code>{" "}
                    on your machine. This dropdown lists those folders.
                  </p>
                </div>

                {/* Models */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">
                      Embedding model
                    </label>
                    <select
                      className="w-full rounded-xl border bg-slate-50 px-3 py-2 text-xs"
                      value={embeddingModel ?? ""}
                      onChange={(e) =>
                        setEmbeddingModel(e.target.value || null)
                      }
                    >
                      <option value="">Use backend default</option>
                      {models.map((m) => (
                        <option key={m} value={m}>
                          {m}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-500 mb-1">
                      Chat model
                    </label>
                    <select
                      className="w-full rounded-xl border bg-slate-50 px-3 py-2 text-xs"
                      value={chatModel ?? ""}
                      onChange={(e) =>
                        setChatModel(e.target.value || null)
                      }
                    >
                      <option value="">Use backend default</option>
                      {models.map((m) => (
                        <option key={m} value={m}>
                          {m}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <label className="flex items-center gap-2 text-xs text-slate-600 mt-1">
                  <input
                    type="checkbox"
                    checked={resetIndex}
                    onChange={(e) => setResetIndex(e.target.checked)}
                  />
                  Full rebuild for this project (drop old vectors)
                </label>

                <button
                  onClick={handleIndex}
                  disabled={isIndexing}
                  className="mt-3 inline-flex items-center justify-center rounded-xl bg-slate-900 text-white text-sm px-4 py-2.5 shadow-sm disabled:opacity-60 disabled:cursor-not-allowed transition hover:bg-slate-800"
                >
                  {isIndexing ? "Indexing…" : "Index directory"}
                </button>

                {/* Progress bar */}
                {indexStatus && (
                  <div className="mt-3 text-xs text-slate-600 space-y-1">
                    <div className="flex justify-between items-center">
                      <span>
                        {indexStatus.state === "running"
                          ? "Indexing in progress…"
                          : indexStatus.state === "pending"
                          ? "Starting indexing…"
                          : indexStatus.state === "done"
                          ? "Indexing complete."
                          : "Indexing error."}
                      </span>
                      <span className="font-mono">
                        {indexStatus.files_done}/{indexStatus.files_total} files
                      </span>
                    </div>
                    <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className="h-2 rounded-full bg-slate-900 transition-all"
                        style={{
                          width:
                            indexStatus.files_total > 0
                              ? `${Math.round(
                                  (indexStatus.files_done /
                                    indexStatus.files_total) *
                                    100
                                )}%`
                              : indexStatus.state === "done"
                              ? "100%"
                              : "5%"
                        }}
                      />
                    </div>
                    <p className="text-[11px] text-slate-500">
                      Chunks processed:{" "}
                      <span className="font-mono">
                        {indexStatus.chunks_done}
                      </span>
                    </p>
                    {indexStatus.state === "error" && indexStatus.error && (
                      <p className="text-[11px] text-red-600">
                        Error: {indexStatus.error}
                      </p>
                    )}
                  </div>
                )}

                {indexInfo && (
                  <div className="mt-3 rounded-xl bg-slate-50 border px-3 py-2 text-xs text-slate-600">
                    <p>
                      Project:{" "}
                      <span className="font-mono">{indexInfo.projectId}</span>
                    </p>
                    <p>
                      Directory:{" "}
                      <span className="font-mono">{indexInfo.dir}</span>
                    </p>
                    <p>
                      Files indexed:{" "}
                      <span className="font-medium">{indexInfo.files}</span>
                    </p>
                    <p>
                      Chunks stored:{" "}
                      <span className="font-medium">{indexInfo.chunks}</span>
                    </p>
                    <p>
                      Embedding model:{" "}
                      <span className="font-mono text-[11px]">
                        {indexInfo.embedModel}
                      </span>
                    </p>
                  </div>
                )}
              </div>
            </motion.section>

            {/* Query */}
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 }}
              className="rounded-2xl bg-white border shadow-sm p-4 md:p-5"
            >
              <h2 className="text-sm font-semibold text-slate-700 mb-3">
                2. Ask your question
              </h2>
              <div className="space-y-3">
                <textarea
                  className="w-full rounded-xl border bg-slate-50 px-3 py-2 text-sm min-h-[80px] focus:outline-none focus:ring-2 focus:ring-slate-300"
                  placeholder="e.g. What are the main limitations of the methods discussed across these papers?"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                />
                <button
                  onClick={handleQuery}
                  disabled={isQuerying}
                  className="inline-flex items-center justify-center rounded-xl bg-slate-900 text-white text-sm px-4 py-2.5 shadow-sm disabled:opacity-60 disabled:cursor-not-allowed transition hover:bg-slate-800"
                >
                  {isQuerying ? "Thinking…" : "Search & Answer"}
                </button>
              </div>
            </motion.section>
          </div>

          {/* Right: results */}
          <motion.section
            initial={{ opacity: 0, x: 8 }}
            animate={{ opacity: 1, x: 0 }}
            className="rounded-2xl bg-white border shadow-sm p-4 md:p-5 flex flex-col gap-4"
          >
            <h2 className="text-sm font-semibold text-slate-700">
              Results & Answer
            </h2>

            {/* Answer */}
            <div className="rounded-xl bg-slate-50 border px-3 py-2 min-h-[80px]">
              <p className="text-xs font-semibold text-slate-500 mb-1">
                Answer
              </p>
              <p className="text-sm text-slate-800 whitespace-pre-wrap">
                {answer || "Run a query to see an answer here."}
              </p>
            </div>

            {/* Top docs */}
            <div className="rounded-xl bg-slate-50 border px-3 py-2">
              <p className="text-xs font-semibold text-slate-500 mb-1">
                Top documents
              </p>
              {docs.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No documents ranked yet.
                </p>
              ) : (
                <ul className="space-y-1 text-xs text-slate-700">
                  {docs.map((d, idx) => (
                    <li key={d.doc_id} className="flex justify-between">
                      <span>
                        {idx + 1}. {d.doc_id}
                      </span>
                      <span className="font-mono">
                        {d.score.toFixed(3)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Chunks */}
            <div className="flex-1 overflow-auto">
              <p className="text-xs font-semibold text-slate-500 mb-1">
                Top chunks
              </p>
              {chunks.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No retrieved chunks yet.
                </p>
              ) : (
                <motion.div
                  className="space-y-3 max-h-[320px] overflow-y-auto pr-1"
                  initial="hidden"
                  animate="visible"
                  variants={{
                    hidden: { opacity: 0 },
                    visible: {
                      opacity: 1,
                      transition: { staggerChildren: 0.05 }
                    }
                  }}
                >
                  {chunks.map((c) => (
                    <motion.div
                      key={`${c.source}-${c.chunk_index}`}
                      variants={{
                        hidden: { opacity: 0, y: 8 },
                        visible: { opacity: 1, y: 0 }
                      }}
                      className="rounded-xl border bg-slate-50 px-3 py-2 text-xs text-slate-800"
                    >
                      <div className="flex justify-between mb-1 text-[11px] text-slate-500">
                        <span>{c.source}</span>
                        <span className="font-mono">
                          {c.score.toFixed(3)}
                        </span>
                      </div>
                      <p className="whitespace-pre-wrap">
                        {c.text.slice(0, 600)}
                        {c.text.length > 600 ? "…" : ""}
                      </p>
                    </motion.div>
                  ))}
                </motion.div>
              )}
            </div>
          </motion.section>
        </div>
      </div>
    </div>
  );
}

export default App;
