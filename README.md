# 📂 On-Device RAG Indexing & Query Assistant  
*A Retrieval-Augmented Generation system powered by Ollama, FastAPI, ChromaDB, and React.*

![Home Page](figures/home.png "On-device document search and LLM question answering, designed for secure workflows.")

**On-Device RAG Indexing & Query Assistant is a fully dockerized, privacy-preserving RAG environment designed for users who care about data security.** Instead of sending your documents to a remote server, all indexing, embedding generation, vector storage, and LLM inference occur locally on your machine. Your files never leave your system, ensuring strong confidentiality guarantees aligned with modern privacy-preserving AI principles.

You can create isolated RAG “projects,” each maintaining its own vector store of PDF, DOCX, and Markdown documents. Rather than uploading files through a web UI, you simply point the app to a directory on your local filesystem. RAG Workspace indexes the documents in place, builds embeddings locally, and enables secure querying over your private corpus via an on-device LLM.

This architecture reflects a privacy-by-design philosophy, eliminating cloud dependencies and reducing exposure to tracking, leakage, or model-provider access — a natural continuation of your work in privacy-preserving machine learning, cryptographic analysis, and secure, trustworthy AI systems.

Ideal for:

- Academic research / literature reviews  
- Engineering documentation search  
- Knowledge-base creation  
- Managing multiple isolated RAG workspaces  

---

## ✨ Features

### 🔹 Multi-project RAG
Create multiple isolated workspaces (e.g., *Thesis*, *Survey Papers*, *Work Notes*).  
Each project gets its own Chroma collection and persists across restarts.

### 🔹 Directory-based ingestion (no uploads!)
The app scans any directory mounted into the container (PDF, DOCX, MD).  
No need to upload files; just organize them locally and index.

### 🔹 Incremental indexing
Indexing a project only re-vectorizes:

- New files  
- Updated files  

Existing vectors stay in place unless you choose a full rebuild.

### 🔹 Model selection from Ollama
The UI automatically lists all Ollama models installed locally.  
You can choose:

- Embedding model  
- Chat model  

Or leave defaults (`nomic-embed-text`, `llama3`).

### 🔹 Clean UI with animations
React + TailwindCSS + Framer Motion = smooth, minimal interface for:

- Project selection  
- Directory selection  
- Indexing progress  
- Query answer  
- Ranked documents & chunks  

### 🔹 Fully dockerized
User runs:

```bash
docker compose up
```


### Architecture
```text
+---------------------------+
|         Frontend          |
| React + Tailwind + Motion |
+------------+--------------+
             |
             v
+---------------------------+
|         Backend           |
| FastAPI · Python RAG      |
| - Directory scanning       |
| - Chunking & embedding     |
| - Chroma vector DB         |
| - Cross-encoder reranking  |
| - Chat generation (Ollama) |
+------------+--------------+
             |
             v
+---------------------------+
|        Ollama LLM         |
|  Embeddings · Chat Models |
+---------------------------+

+---------------------------+
|         Chroma DB         |
|   Persistent per-project  |
+---------------------------+
```

### Installation
1. Clone the repostiroy
```bash
git clone https://github.com/<yourname>/rag-workspace.git
cd rag-workspace
```

2. Add your documents
```text
rag-workspace/
 └─ user_docs/
      ├─ thesis/
      ├─ survey/
      └─ notes/
```
These directories appear automatically in the UI.

3. Start the stack
```bash
docker compose up --build
```

4. Pull models (first run only)
```bash
docker exec -it ollama ollama pull nomic-embed-text
docker exec -it ollama ollama pull llama3
```
To see list of models:
```bash
docker exec -it ollama ollama list
```

5. Open the app: http://localhost:3000


🧠 Usage Guide
1. Create a project
Use the "+ Project" button to make workspaces like:
- Thesis 2025
- RAG Experiments
- LLM Benchmarks

2. Select a directory
- Choose one of the mounted folders (from user_docs/).

3. (Optional) Select embedding/chat models
- All local Ollama models appear in dropdowns.

4. Index the directory
- Click “Index directory”.
- Only new or changed files are vectorized.
- Use “Full rebuild” if you want to discard old vectors.

5. Query your data
Ask questions like:
> “What are the main limitations discussed across the GAN papers?”
“Summarize the methodology differences between the reviewed articles.”

The app returns:
- Final answer
- Top documents
- Top chunks (reranked by cross-encoder)


### 📁 Folder Structure
```text
rag-workspace/
├─ backend/
│  ├─ app/
│  │  ├─ config.py
│  │  ├─ main.py
│  │  ├─ models.py
│  │  ├─ rag.py
│  │  ├─ file_scanner.py
│  │  └─ projects_store.py
├─ frontend/
│  ├─ src/
│  │  ├─ App.tsx
│  │  ├─ lib/api.ts
│  │  └─ main.tsx
├─ user_docs/         # <-- Your folders go here
├─ docker-compose.yml
└─ README.md
```

💾 Persistence
Everything persists between restarts:
- Project list (projects.json)
- Each project’s vector collection (stored in Chroma volume)
- Cached embeddings
- Cached Ollama models (ollama-data volume)


Run anytime:
```bash
docker compose up
```
And everything is exactly as you left it.

🧪 Tech Stack
- Frontend: React, Vite, TailwindCSS, Framer Motion
- Backend: FastAPI, Python, SentenceTransformers
- Vector DB: ChromaDB
- LLM Runtime: Ollama
- Infrastructure: Docker Compose
