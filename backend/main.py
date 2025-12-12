import os
import shutil
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEndpoint, HuggingFaceEndpointEmbeddings
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from huggingface_hub import InferenceClient
from langchain_core.language_models.llms import LLM
from typing import Any, List, Optional, Mapping
from langchain_core.callbacks.manager import CallbackManagerForLLMRun
from dotenv import load_dotenv

# Load .env file explicitly from the backend directory
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for RAG
vector_store = None
qa_chain = None
uploaded_files_dir = "uploaded_docs"

# Ensure upload directory exists
os.makedirs(uploaded_files_dir, exist_ok=True)

# Configuration
# NOTE: User must provide HUGGINGFACEHUB_API_TOKEN in env or we can accept it in request header
# For simplicity, we'll try to get it from os.environ
HF_TOKEN = os.getenv("HUGGINGFACEHUB_API_TOKEN")

if not HF_TOKEN:
    print("WARNING: HUGGINGFACEHUB_API_TOKEN not found in environment variables.")

# Initialize Embeddings (API)
# Using the new class to avoid 410 Gone errors from deprecated endpoint
embedding_model = HuggingFaceEndpointEmbeddings(
    model="sentence-transformers/all-MiniLM-L6-v2",
    huggingfacehub_api_token=HF_TOKEN
)

class HFChatLLM(LLM):
    model_id: str = "HuggingFaceH4/zephyr-7b-beta"
    hf_token: str
    client: Any = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.client = InferenceClient(token=self.hf_token)

    @property
    def _llm_type(self) -> str:
        return "hf_chat_llm"

    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> str:
        messages = [{"role": "user", "content": prompt}]
        try:
            response = self.client.chat_completion(
                messages=messages, 
                model=self.model_id, 
                max_tokens=512
            )
            content = response.choices[0].message.content
            # Clean up artifacts often returned by Zephyr/Mistral in this mode
            prefixes_to_remove = ["[ASST]:", "Assistant:", "AI:", "<|assistant|>"]
            for prefix in prefixes_to_remove:
                if content.strip().startswith(prefix):
                    content = content.strip()[len(prefix):].strip()
            return content
        except Exception as e:
            return f"Error generating response: {str(e)}"

class ChatRequest(BaseModel):
    question: str

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    global vector_store, qa_chain
    
    # Save file locally
    file_path = os.path.join(uploaded_files_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Determine loader
    if file.filename.endswith(".pdf"):
        loader = PyPDFLoader(file_path)
    elif file.filename.endswith(".docx"):
        loader = Docx2txtLoader(file_path)
    else:
        # Simple cleanup
        os.remove(file_path)
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF or DOCX.")
    
    try:
        documents = loader.load()
        
        # Split text
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        texts = text_splitter.split_documents(documents)
        
        if not texts:
             raise HTTPException(status_code=400, detail="Could not extract text from file.")

        # Create/Update Vector Store
        # For this simple app, we are recreating the store on each upload for simplicity 
        # (or "Just parse one PDF" as per requirements)
        vector_store = FAISS.from_documents(texts, embedding_model)
        
        # Initialize LLM
        # using custom wrapper for Chat API
        llm = HFChatLLM(hf_token=HF_TOKEN)
        
        # Create QA Chain
        # Strict Prompt Template for RAG
        template = """<|system|>
You are a professional assistant for document analysis. 
1. Use ONLY the provided Context to answer the Question.
2. If the answer is NOT in the Context, strictly say: "I cannot find relevant information in the document regarding your question."
3. Do NOT use your own outside knowledge.
4. Keep the answer concise and to the point.
</s>
<|user|>
Context:
{context}

Question:
{question}
</s>
<|assistant|>"""
        
        prompt = PromptTemplate(template=template, input_variables=["context", "question"])
        
        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=vector_store.as_retriever(search_kwargs={"k": 5}),
            chain_type_kwargs={"prompt": prompt}
        )
        
        return {"message": f"Successfully processed {file.filename}. You can now start chatting!", "filename": file.filename}

    except Exception as e:
        import traceback
        traceback.print_exc()
        # Cleanup on failure
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/chat")
async def chat(request: ChatRequest):
    global qa_chain
    
    if not qa_chain:
        raise HTTPException(status_code=400, detail="Please upload a document first.")
    
    try:
        # Run chain
        response = qa_chain.invoke({"query": request.question})
        return {"answer": response["result"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
