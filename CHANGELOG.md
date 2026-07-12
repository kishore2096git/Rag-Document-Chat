# 📜 RAG Document Chatbot - Project Changelog & History

This changelog acts as a chronological record of all changes, debugging phases, and architectural updates made to this repository.

---

## 🌟 Development History Summary

```mermaid
gitGraph
    commit id: "Initial Commit (Main)"
    branch feature/chat-memory
    checkout feature/chat-memory
    commit id: "Add chat memory backend + frontend"
    checkout main
    branch feature/multi-doc-multilingual
    checkout feature/multi-doc-multilingual
    commit id: "Add FAISS appending & Multilingual embeddings"
    branch feature/react-frontend-cloud
    checkout feature/react-frontend-cloud
    commit id: "Fix PyTorch c10.dll error"
    commit id: "Fix Zephyr API deprecation (Swap to Qwen)"
    commit id: "Migrate Streamlit to React (Vite)"
    commit id: "Add Azure Free Tier instructions"
```

---

## 📅 Chronological Logs

### Phase 1: Core Setup (`main` branch)
*   **Aesthetics & Setup:** Implemented microservices structure (decoupled backend & frontend) with high-contrast Mild Light CSS styles in Streamlit.
*   **Vector Engine:** Setup FAISS vector store with local PyPDF loaders.
*   **LLM Model:** Configured `HuggingFaceH4/zephyr-7b-beta` as the primary LLM engine.
*   **Limitation:** Queries were stateless (no context memory), and uploading a new document overwrote the previous one.

### Phase 2: Chat Memory (`feature/chat-memory` branch)
*   **Added Memory Pipeline:** Updated the frontend to store and send the chat history array in `/chat` requests.
*   **Contextualizer Module:** Created a prompt template in `backend/main.py` that reformulates user follow-up questions (e.g., *"tell me more about it"*) into standalone queries before retrieving documents.

### Phase 3: Scaling Capability (`feature/multi-doc-multilingual` branch)
*   **Multi-Document Queries:** Modified the vector indexing logic from overwriting to appending (`vector_store.add_documents`), enabling queries across multiple uploaded files.
*   **Multilingual Support:** Swapped the embedding model from `all-MiniLM-L6-v2` to `paraphrase-multilingual-MiniLM-L12-v2` to support semantic search in multiple languages.
*   **Reset API:** Added the `/reset` endpoint in the backend to clear the FAISS index database.

### Phase 4: Production Upgrades & Bug Fixes (`feature/react-frontend-cloud` - Active Branch)
*   **Issue Resolved: PyTorch DLL Load Error (`c10.dll` / WinError 126)**
    *   *Cause:* PyTorch was installed as a sub-dependency of `sentence-transformers` in the virtual environment. On Windows, PyTorch requires the Microsoft Visual C++ Redistributable. The backend server crashed on startup because the runtime library was missing.
    *   *Fix:* Removed the unused `sentence-transformers` and `torch` packages from `requirements.txt` and uninstalled them from `.venv`. Since embeddings and LLM generations are processed in the cloud (via Hugging Face API), local PyTorch is not needed. This resolved the crash.
*   **Issue Resolved: Port 8000 Blockage**
    *   *Cause:* Reloader processes from previous crashes remained running in the background.
    *   *Fix:* Identified process `4808` holding onto port 8000 and force-killed it to free the port.
*   **Issue Resolved: Zephyr-7b-beta API Deprecation**
    *   *Cause:* Hugging Face deprecated `HuggingFaceH4/zephyr-7b-beta` on their serverless API, causing the chat endpoint to fail with *"The requested model is not supported by any provider you have enabled"*.
    *   *Fix:* Created a diagnostic script, tested several models, and updated the backend model to **`Qwen/Qwen2.5-72B-Instruct`** (which is fully supported on the serverless API).
*   **VS Code Configuration:** Wrote `.vscode/settings.json` workspace files at the project root and subfolder to link VS Code's linter to the project's local virtual environment (`.venv`), resolving import errors.
*   **React Frontend Migration:**
    *   *Streamlit Backup:* Moved Streamlit code to `/frontend-streamlit`.
    *   *React Integration:* Set up Node.js LTS and initialized a React + Vite project in the `/frontend` folder.
    *   *Modern UI:* Designed a clean, light glassmorphic user interface using custom CSS. Added drag-and-drop file upload, active files checklists, a chat panel with markdown formatting, and a clear button.
*   **Azure Deployment Layout:** Configured instructions for Azure Static Web Apps (Free tier for React frontend) and Azure App Service (F1 Free plan for FastAPI backend).
