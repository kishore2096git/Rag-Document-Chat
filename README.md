# 📘 RAG Document Chatbot - Professional Documentation

## 1. Executive Summary
This project is a **Retrieval-Augmented Generation (RAG)** system designed to allow users to interact strictly with the content of their uploaded documents (PDF/DOCX). It eliminates the need to manually search through large files by enabling a natural language chat interface that retrieves relevant sections and generates precise answers using a Large Language Model (LLM).

The system is built with a **microservices-oriented architecture** (decoupled Frontend and Backend) to ensure scalability, maintainability, and clean separation of concerns.

---

## 2. High-Level Architecture

The system follows a standard Client-Server architecture with a specialized RAG pipeline.

```mermaid
graph TD
    User[User] -->|Uploads File| FE[Frontend (Streamlit)]
    User -->|Asks Question| FE
    
    subgraph "Frontend Layer"
        FE
    end
    
    FE -->|HTTP API Requests| BE[Backend (FastAPI)]
    
    subgraph "Backend Layer"
        BE
        Splitter[Text Splitter]
        Embed[HF Embeddings]
        VectorDB[(FAISS Vector Store)]
        LLM[Custom LLM Wrapper]
    end
    
    subgraph "External Services"
        HF_API[Hugging Face Inference API]
    end

    %% Data Flow - Upload
    BE -->|Raw Text| Splitter
    Splitter -->|Chunks| Embed
    Embed -->|Vectors| VectorDB
    
    %% Data Flow - Chat
    BE -->|Query| VectorDB
    VectorDB -->|Retrieved Context| LLM
    LLM -->|Prompt + Context| HF_API
    HF_API -->|Answer| LLM
    LLM -->|Cleaned Response| BE
    BE -->|JSON| FE
```

---

## 3. Technology Stack & Decision Matrix

We selected the following technologies based on performance, cost-efficiency (Free Tier compatibility), and industry standards.

| Component | Technology | Reasoning |
| :--- | :--- | :--- |
| **Backend Framework** | **FastAPI** | Selected for its high performance (Asynchronous), automatic API documentation (Swagger UI), and type safety with Pydantic. It is the industry standard for Python AI microservices. |
| **Frontend Framework** | **Streamlit** | Chosen for rapid prototyping and its ability to handle data visualization and file uploads with minimal boilerplate. It allows for a clean, reactive UI purely in Python. |
| **Orchestration** | **LangChain** | The de-facto framework for building LLM applications. It abstracts the complexity of chaining retrieval, prompt engineering, and LLM interaction. |
| **Vector Store** | **FAISS** (Facebook AI Similarity Search) | An in-memory vector store that is extremely fast and requires no external database setup (unlike Pinecone or Weaviate), making it ideal for this local-file deployment. |
| **LLM Provider** | **Hugging Face** (Zephyr-7b-beta) | A high-quality open-source model. We chose **Zephyr-7b-beta** over Mistral-v0.2 because Zephyr offers superior instruction-following capabilities on the free tier without aggressive alignment blocking. |
| **Embeddings** | **all-MiniLM-L6-v2** | A lightweight, fast, and highly effective sentence transformer model optimized for semantic search. |

---

## 4. Key Implementation Details & Challenges

### 4.1. The "Free Tier" Challenge (API Restrictions)
**Problem:** The Hugging Face Free Inference API restricts "text-generation" tasks for popular models like Mistral and Zephyr, often returning an error: *`Model is not supported for task text-generation`*.
**Solution:** We implemented a **Custom LLM Wrapper (`HFChatLLM`)**.
- Instead of using the standard `HuggingFaceEndpoint` (which uses the blocked `text-generation` endpoint), we pioneered a custom class inheriting from `LLM`.
- This wrapper routes requests to the **Conversational (Chat Completion)** API endpoint, which is allowed on the free tier, ensuring reliable access to high-quality models.

### 4.2. Strict Anti-Hallucination Prompting
**Problem:** LLMs tend to use their pre-trained knowledge. If reading a resume, asking "What is the capital of France?" might still return "Paris" even if not in the document.
**Solution:** We implemented a **Strict System Prompt**:
> *1. Use ONLY the provided Context to answer.*
> *2. If the answer is NOT in the Context, strictly say: "I cannot find relevant information..."*
This ensures the system acts as a strict document analyzer, not a general chatbot.

### 4.3. High-Contrast "Mild Light" UI
**Problem:** Standard dark modes can suffer from contrast issues (black text on dark backgrounds).
**Solution:** We implemented a custom CSS injection in Streamlit that forces:
- **Soft White Backgrounds (`#f5f7f9`)** for reduced eye strain.
- **High-Contrast Dark Text (`#31333F`)** for maximum readability.
- **Glassmorphism:** Elements have subtle borders and shadows to create depth.

---

## 5. Setup & Installation Guide

### Prerequisites
- Python 3.9+
- A Hugging Face API Token

### Step 1: Backend Setup
```bash
cd backend
pip install -r requirements.txt
# Create .env file with HUGGINGFACEHUB_API_TOKEN=your_token
uvicorn main:app --reload
```

### Step 2: Frontend Setup
```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

---

## 6. API Reference

### `POST /upload`
- **Description:** Uploads and processes a PDF/DOCX file.
- **Input:** `Multipart/Form-Data` file.
- **Process:** Extraction -> Chunking (1000 chars) -> Embedding -> FAISS Indexing.
- **Output:** `{"message": "Successfully processed..."}`

### `POST /chat`
- **Description:** Asks a question about the active document.
- **Input:** `{"question": "What is the encoder?"}`
- **Process:** Vector Search (Top 5 chunks) -> Prompt Construction -> LLM Inference.
- **Output:** `{"answer": "The encoder is composed of..."}`

---

*Generated by Antigravity Agent - 2025*
