# 📘 RAG Document Chatbot: Comprehensive Technical Documentation

## 1. Project Goal
The primary objective of this project is to build a **Retrieval-Augmented Generation (RAG)** system.
- **Problem:** Standard LLMs (like ChatGPT) do not know about your private documents (PDFs/DOCXs) and cannot answer questions specific to them.
- **Solution:** We build a bridge. We "retrieve" relevant parts of your document and feed them to the LLM so it can "generate" an answer based *only* on that content.
- **Strictness:** The system interprets documents strictly, refusing to answer irrelevant questions (e.g., asking about the capital of France when analyzing a resume).

---

## 2. Architecture & Communication Flow

The system uses a **Client-Server Microservices Architecture**.

### High-Level Diagram
```mermaid
graph LR
    subgraph "Terminal 2: Frontend"
        UI[Streamlit App]
        Browser[Web Browser]
    end

    subgraph "Terminal 1: Backend"
        API[FastAPI Server]
        Logic[RAG Logic / LangChain]
        DB[(FAISS Vector Store)]
    end

    subgraph "External Cloud"
        HF[Hugging Face API]
    end

    Browser <-->|User Interaction| UI
    UI <-->|HTTP Requests (JSON)| API
    API <-->|Python Calls| Logic
    Logic <-->|Embeddings| DB
    Logic <-->|Inference| HF
```

### How Components Talk to Each Other
1.  **Frontend (Streamlit)**: acts as the "face". It captures user input (files, text) but does *no* heavy processing. It packages data into **HTTP Requests** and sends them to port 8000.
2.  **Backend (FastAPI)**: acts as the "brain". It sits on port 8000, waiting for requests. When it gets a file or question, it runs the complex logic (LangChain, Vector Search) and returns the result as **JSON**.

---

## 3. Why Two Terminals?
This is a critical concept in modern web development. We are running **two separate computer programs** that talk to each other over a local network.

1.  **Terminal 1 (The Backend Server):**
    - **Command:** `uvicorn backend.main:app --reload`
    - **Role:** This process is a *Daemon* or *Server*. It runs forever (until you stop it). It has no visual interface. It purely listens for data coming in on `http://localhost:8000`.
    - **Why it needs its own terminal:** If you close this terminal, the "Brain" dies. The frontend will have no one to talk to (`Connection Refused` error).

2.  **Terminal 2 (The Frontend Interface):**
    - **Command:** `streamlit run frontend/app.py`
    - **Role:** This process generates the website you see in your browser. It tells your browser how to draw buttons and text.
    - **Why it needs its own terminal:** It is a separate python process. While Streamlit is running, it blocks the terminal, so you can't run the backend in the same window simultaneously.

---

## 4. Step-by-Step Execution Flow

### A. The Upload Flow
1.  **User** drops a PDF into the Streamlit UI.
2.  **Frontend** sends a `POST /upload` request to the Backend with the file binary.
3.  **Backend** saves the file locally to `uploaded_docs/`.
4.  **Backend** uses `PyPDFLoader` to extract text from the PDF.
5.  **Backend** splits the text into small "chunks" (1000 characters each) using `RecursiveCharacterTextSplitter`.
6.  **Backend** sends these chunks to **Hugging Face** to turn them into numbers (Embeddings).
7.  **Backend** stores these numbers in **FAISS** (our fast in-memory database).
8.  **Backend** responds: "File processed successfully."

### B. The Chat Flow
1.  **User** asks: "What is an encoder?"
2.  **Frontend** sends `POST /chat` with `{"question": "What is an encoder?"}`.
3.  **Backend** takes the question and turns it into numbers (Embedding).
4.  **Backend** searches **FAISS**: "Find me the 5 text chunks most similar to this question."
5.  **Backend** constructs a **Prompt**:
    > "System: Answer using ONLY this context: [Chunk 1, Chunk 2...] User: What is an encoder?"
6.  **Backend** sends this prompt to the **Hugging Face LLM** (Zephyr).
7.  **LLM** generates the answer.
8.  **Backend** cleans the answer (removes weird prefixes like `[ASST]:`).
9.  **Backend** responds with the clear text Answer.
10. **Frontend** displays the answer in a chat bubble.

---

## 5. Errors We Faced & Fixes
| Error | Cause | Fix |
| :--- | :--- | :--- |
| **PyTorch DLL Error (WinError 1114)** | The local `sentence-transformers` library tried to use GPU drivers that clashed with Windows system files. | **Fix:** Switched to `HuggingFaceEndpointEmbeddings`. Instead of doing heavy math on your laptop, we send the text to Hugging Face's servers to get embeddings. |
| **Hugging Face 410 (Deprecated)** | The URL `api-inference.huggingface.co` was retired by Hugging Face recently. | **Fix:** Updated the code to use the modern `InferenceClient` and `langchain_huggingface` library which uses the new `router.huggingface.co` system. |
| **"Model not supported for text-generation"** | On the free tier, models like Zephyr/Mistral are restricted to "Conversational" tasks only. Direct text generation is blocked. | **Fix:** We wrote a **Custom Driver (`HFChatLLM`)**. This driver tricks the system by formatting our request as a "Chat" (User/Assistant) instead of a raw text completion, bypassing the block. |
| **Hallucinations (Answering unrelated Qs)** | The model would answer general questions (e.g., "Capital of France") using its own training data instead of the PDF. | **Fix:** Improved Prompt Engineering. We added strict instructions: *"If the answer is NOT in the Context, strictly say: I cannot find relevant information."* |
| **UI Visibility Issues** | Code was using a Dark Theme, and Streamlit defaults caused poor contrast (Black text on Black BG). | **Fix:** Injected Custom CSS into Streamlit to enforce a "Mild Light Theme" with high-contrast text and glassmorphism styling. |

---

## 6. Tech Stack
- **Language:** Python 3.13
- **Frameworks:** FastAPI (Backend), Streamlit (Frontend), LangChain (Orchestrator).
- **AI Models:** 
    - LLM: `HuggingFaceH4/zephyr-7b-beta` (Smart, free instruction-following model).
    - Embeddings: `sentence-transformers/all-MiniLM-L6-v2` (Fast semantic search).
- **Tools:** FAISS (Vector DB), Git (Version Control).

---

## 7. Phase 2 Update: Conversational Memory (Feature Addition)

### Overview
In this phase, we upgraded the system from a stateless Question-Answer engine to a **Conversational Agent**.
- **Before:** Each question was treated in isolation. "What is it?" would fail because the system didn't know what "it" was.
- **After:** The system now understands context. It "remembers" previous turns and can resolve pronouns like "it", "he", or "that".

### Implementation Logic
We implemented a **"Two-Step Agent"** workflow in the backend:

1.  **Frontend Update:**
    - The Streamlit app now sends the entire `chat_history` (list of previous user/ai messages) to the backend along with the new question.
2.  **Backend Update (`Contextualizer`):**
    - When a request comes in, the backend checks for `chat_history`.
    - It uses the LLM to **Rephrase** the question.
    - *Input:* History=["User: Who is Vaswani?", "AI: Vaswani is..."] + New Question="What did he write?"
    - *LLM Output (Rephrased):* "What did Vaswani write?"
3.  **Retrieval & Answer:**
    - The system searches the vector database using the *Rephrased Question*, ensuring it finds the correct documents even if the user used pronouns.

This makes the system feel much more intelligent an "Agent-like".

---

## 8. Phase 3 Update: Multi-Document & Multilingual Support (Feature Addition)

### Goal
Transform the system into a "Polyglot Research Assistant" capable of handling multiple documents simultaneously.

1.  **Multi-Document Knowledge Base:**
    *   **Logic Change:** Switched from "Overwrite" mode to "Append" mode.
    *   **Workflow:** Users can upload Document A, then Document B, and the AI answers questions based on *both*.
    *   **Supported Formats:** Added support for `.txt` files (in addition to `.pdf` and `.docx`).
    *   **UI:** Implemented a dynamic "Add Another Document" workflow that clears the uploader after each success.

2.  **Multilingual Capabilities:**
    *   **Model:** Switched embeddings to `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
    *   **Benefit:** Enables Cross-Language RAG (e.g., Upload a Spanish document -> Ask in English -> Get English answer).

3.  **Refined "Hallucination Control":**
    *   **Problem:** AI was using internal knowledge (e.g., naming Indian states when asked, even if unrelated to the doc).
    *   **Fix:** Updated System Prompt with strict "Context-Only" rules and negative constraints ("Do NOT use your own knowledge", "Do NOT include extra definitions").

4.  **Files Changed:**
    *   `backend/main.py`: Update `/upload` logic, imports, prompt templates, and switching embedding model.
    *   `frontend/app.py`: New "Fire-and-Forget" uploader UI, Active Files list.
