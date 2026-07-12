# 📘 RAG Document Chatbot - React & FastAPI (Azure Ready)

This branch contains the modernized **Retrieval-Augmented Generation (RAG)** chatbot. The microservices architecture separates a high-performance **React (Vite)** frontend from a **FastAPI** backend to ensure instant rendering, multilingual vector searches, and state-of-the-art conversational memory.

---

## 1. Project Architecture

```mermaid
graph TD
    User[User Browser] -->|Interacts| FE[React Frontend (Vite)]
    User -->|Asks Question| FE
    
    subgraph "Local / Production Client"
        FE
    end
    
    FE -->|HTTP API Requests| BE[FastAPI Backend]
    
    subgraph "Backend Layer"
        BE
        Splitter[Recursive Text Splitter]
        Embed[Multilingual Embeddings]
        VectorDB[(FAISS Vector Store)]
        LLM[Custom LLM Client]
    end
    
    subgraph "External Cloud"
        HF_API[Hugging Face Serverless Inference API]
    end

    %% Upload pipeline
    BE -->|Raw Text| Splitter
    Splitter -->|Chunks| Embed
    Embed -->|Vectors| VectorDB
    
    %% Query pipeline
    BE -->|Query + History| LLM
    LLM -->|Rephrased Prompt| VectorDB
    VectorDB -->|Retrieved Context| BE
    BE -->|Context + Query| HF_API
    HF_API -->|Answer| BE
    BE -->|JSON Response| FE
```

---

## 2. Key Features on this Branch

1. **Modern React Frontend:** Migrated from Streamlit to a premium React web interface with glassmorphism styling, clean animations, and a responsive layout.
2. **Conversational Memory:** The backend stores and analyzes conversation history, rephrasing follow-up questions (like *"explain more about it"*) into standalone queries before searching the database.
3. **Multi-Document Indexing:** Upload multiple files (PDF, DOCX, TXT) to accumulate knowledge in the FAISS vector index. Use the **Clear Database** button to reset the session.
4. **Multilingual Embeddings:** Uses the `paraphrase-multilingual-MiniLM-L12-v2` model to support cross-language search and queries.
5. **High-Performance Inference:** Uses the `Qwen/Qwen2.5-72B-Instruct` model hosted on Hugging Face's serverless Inference API for quick and accurate instruction following.

---

## 3. Technology Stack

| Layer | Component | Description / Benefits |
| :--- | :--- | :--- |
| **Frontend** | **React (Vite)** | Blazing fast local dev, tiny bundle sizes, responsive UI rendering. |
| **Backend** | **FastAPI** | High-performance async Python framework, automatic documentation. |
| **Orchestration**| **LangChain** | Manages prompt templates, loaders, text splitting, and vector retrievals. |
| **Vector DB** | **FAISS** | Fast, local, in-memory vector storage. Requires no cloud configuration. |
| **Embeddings** | **Multilingual MiniLM**| High-accuracy semantic vectorization in 50+ languages. |
| **LLM Model** | **Qwen-2.5-72B** | Highly capable open-source instruction-following LLM. |

---

## 4. Setup & Installation Guide

### Prerequisites
* Python 3.9+
* Node.js LTS (v18+)
* Hugging Face Access Token

---

### Step 1: Backend Setup
1. Open a terminal and navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Activate the python virtual environment:
   * **PowerShell:** `.venv\Scripts\Activate.ps1`
   * **Command Prompt (cmd):** `.venv\Scripts\activate.bat`
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the `backend/` folder and add your Hugging Face API token:
   ```env
   HUGGINGFACEHUB_API_TOKEN=your_hugging_face_token
   ```
5. Start the FastAPI server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

---

### Step 2: Frontend Setup
1. Open a second terminal and navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install the Node packages:
   ```bash
   npm install
   ```
3. Start the React development server:
   ```bash
   npm run dev
   ```
4. Open your browser and go to **`http://localhost:5173/`** to chat with your documents.

---

## 5. Azure Free-Tier Deployment Guide

You can host this entire microservice application for **$0/month** on Microsoft Azure using the following setup:

### A. Frontend: Azure Static Web Apps (Free Plan)
1. Push your code to a GitHub repository.
2. In the Azure Portal, create a new **Static Web App** resource.
3. Link your GitHub account and select this repository and the branch `feature/react-frontend-cloud`.
4. Set the build presets:
   * **App location:** `/frontend`
   * **Api location:** (leave empty)
   * **Output location:** `dist`
5. Azure will generate a GitHub Actions workflow file that builds and deploys your React frontend automatically on every commit.

### B. Backend: Azure App Service (F1 Free Linux Plan)
1. In the Azure Portal, create a new **App Service** web application.
2. Select **Python 3.11** runtime stack, **Linux** OS, and choose the **F1 (Free)** Pricing Plan.
3. In the Web App **Configuration** settings:
   * Add the Environment Variable: `HUGGINGFACEHUB_API_TOKEN = <your_token>`
   * Add the Startup Command: `uvicorn main:app --host 0.0.0.0 --port 8000` (FastAPI deployment command).
4. Deploy the `backend/` folder contents using Local Git or GitHub Actions integration.
