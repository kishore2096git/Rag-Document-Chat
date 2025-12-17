import os
import shutil
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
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
# Using Multilingual model for Cross-Language RAG
# User prefers API over local execution despite potential 502 errors
embedding_model = HuggingFaceEndpointEmbeddings(
    model="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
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
                max_tokens=256
            )
            content = response.choices[0].message.content
            # Clean up artifacts often returned by Zephyr/Mistral in this mode
            prefixes_to_remove = ["[ASST]:", "Assistant:", "AI:", "<|assistant|>", "<|>", "Based on the context"]
            for prefix in prefixes_to_remove:
                if content.strip().startswith(prefix):
                    content = content.strip()[len(prefix):].strip()
            return content
        except Exception as e:
            return f"Error generating response: {str(e)}"

class ChatRequest(BaseModel):
    question: str
    chat_history: List[dict] = [] # List of {"role": "user/assistant", "content": "..."}

# Global list to track active files
active_filenames = []

@app.post("/reset")
async def reset_knowledge_base():
    global vector_store, qa_chain, active_filenames
    vector_store = None
    qa_chain = None
    active_filenames = []
    
    # Optional: Delete files from disk
    if os.path.exists(uploaded_files_dir):
        shutil.rmtree(uploaded_files_dir)
        os.makedirs(uploaded_files_dir, exist_ok=True)
        
    return {"message": "Knowledge base cleared."}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    global vector_store, qa_chain, active_filenames
    
    # Save file locally
    file_path = os.path.join(uploaded_files_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Determine loader
    if file.filename.endswith(".pdf"):
        loader = PyPDFLoader(file_path)
    elif file.filename.endswith(".docx"):
        loader = Docx2txtLoader(file_path)
    elif file.filename.endswith(".txt"):
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        # Simple cleanup
        os.remove(file_path)
        raise HTTPException(status_code=400, detail="Unsupported file format. Please upload PDF, DOCX, or TXT.")
    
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
        if vector_store is None:
            # First document
            vector_store = FAISS.from_documents(texts, embedding_model)
        else:
            # Append to existing
            vector_store.add_documents(texts)
            
        if file.filename not in active_filenames:
            active_filenames.append(file.filename)
        
        # Initialize LLM
        # using custom wrapper for Chat API
        llm = HFChatLLM(hf_token=HF_TOKEN)
        
        # Create QA Chain
        # Strict Prompt Template for RAG
        template = """<|system|>
You are a strict documentation assistant.
Rules:
1. Answer ONLY the specific question asked. 
2. Do NOT include extra information or other definitions found in the context.
3. If the Context does not contain the answer, say "Data not found."
4. Be crisp and direct. Max 50 words.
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
            retriever=vector_store.as_retriever(search_kwargs={"k": 3}),
            chain_type_kwargs={"prompt": prompt}
        )
        
        return {"message": f"Successfully processed {file.filename}.", "filename": file.filename, "active_files": active_filenames}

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
        # 1. Determine the actual search query
        search_query = request.question
        
        # If we have history, we might need to rephrase the question
        if request.chat_history:
            # Construct a prompt for the "Contextualizer" Agent
            history_text = ""
            for msg in request.chat_history[-4:]: # Only look at last 4 messages for context
                role = "User" if msg.get("role") == "user" else "Assistant"
                content = msg.get("content", "")
                history_text += f"{role}: {content}\n"
            
            rephrase_prompt = f"""<|system|>
You are an expert at rephrasing questions.
Given the following conversation history and a follow-up question, rephrase the follow-up question to be a standalone question.
If the follow-up question is already standalone, return it exactly as is.
Do NOT answer the question. Only rephrase it.
</s>
<|user|>
Chat History:
{history_text}

Follow-up Question:
{request.question}

Standalone Question:
</s>
<|assistant|>"""
            
            # We need access to the LLM to run this rephrasing
            # We can access it via the qa_chain.llm provided it is accessible
            # Or simpler: just re-instantiate or use the helper if we had one.
            # Fortunately valid `llm` instance is buried in `qa_chain.llm_chain.llm`
            # But let's just create a quick instance or use the one we have if we made it global.
            # Since `qa_chain` is global and has the LLM, let's try to use it.
            
            # Actually, `qa_chain.combine_documents_chain.llm_chain.llm` is deep.
            # Let's just create a new lightweight instance for this metadata task or make LLM global.
            # Making LLM global is easier.
            
            llm_for_rephrase = HFChatLLM(hf_token=HF_TOKEN)
            search_query = llm_for_rephrase.invoke(rephrase_prompt)
            print(f"DEBUG: Original: {request.question} -> Rephrased: {search_query}")
            
        # 2. Run chain with the (potentially rephrased) query
        response = qa_chain.invoke({"query": search_query})
        
        # 3. Return the result (and maybe the rephrased query for debug)
        return {
            "answer": response["result"],
            "debug_rephrased_question": search_query
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing question: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
