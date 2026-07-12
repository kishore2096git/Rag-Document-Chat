import streamlit as st
import requests
import json

# Backend URL
BACKEND_URL = "http://localhost:8000"

st.set_page_config(page_title="RAG Chatbot", layout="wide", page_icon="🤖")

# Custom CSS for rich aesthetics
st.markdown("""
<style>
    /* Global Reset & Light Theme */
    .stApp {
        background-color: #f5f7f9;
        color: #31333F;
    }
    
    /* Input Fields */
    .stTextInput > div > div > input {
        color: #31333F;
        background-color: #ffffff;
        border: 1px solid #d1d5db;
    }
    
    /* Header Styling */
    h1 {
        font-family: 'Inter', sans-serif;
        color: #1f2937;
        font-weight: 800;
        font-size: 3rem;
        padding-bottom: 10px;
    }
    
    /* Chat Message Bubbles */
    .stChatMessage {
        background-color: #ffffff !important;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
    
    /* Ensure text inside chat is dark */
    .stChatMessage p, .stChatMessage div {
        color: #31333F !important;
    }
    
    /* User Message distinct style (Mild Blue) */
    .stChatMessage[data-testid="stChatMessage"]:nth-child(odd) {
        background-color: #eef2ff !important;
        border: 1px solid #c7d2fe;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e5e7eb;
    }
    
    /* Upload Area */
    [data-testid="stFileUploader"] {
        background-color: #ffffff;
        border: 2px dashed #3b82f6;
        border-radius: 10px;
        padding: 20px;
    }
    
    /* Fix weird white boxes (Streamlit containers) */
    div[data-testid="stVerticalBlock"] > div {
        background-color: transparent;
    }
    
    /* Scrollbar */
    ::-webkit-scrollbar {
        width: 10px;
        background: #f5f7f9;
    }
    ::-webkit-scrollbar-thumb {
        background: #cbd5e1;
        border-radius: 5px;
    }
</style>
""", unsafe_allow_html=True)

st.title("📘 RAG Document Chat")
st.markdown("### 🤖 Ask your document anything. It's fast and powered by AI.")

# Sidebar for File Upload
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4712/4712035.png", width=50)

    # Dynamic Header based on state
    has_active_files = "active_files" in st.session_state and len(st.session_state["active_files"]) > 0
    
    if has_active_files:
        st.header("Add Another Document")
    else:
        st.header("Upload Document")

    # Uploader
    # We use a unique key based on the number of active files to force a reset after success
    # This gives the "clearing" effect without complex loop logic
    uploader_key = f"uploader_{len(st.session_state.get('active_files', []))}"
    
    uploaded_file = st.file_uploader(
        "Drop your file here", 
        type=['pdf', 'docx', 'txt'], 
        accept_multiple_files=False,
        key=uploader_key
    )
    
    if uploaded_file:
        with st.spinner(f"Processing {uploaded_file.name}..."):
            files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
            try:
                response = requests.post(f"{BACKEND_URL}/upload", files=files)
                if response.status_code == 200:
                    st.success(f"✅ Uploaded: {uploaded_file.name}")
                    
                    # Update active files list
                    data = response.json()
                    if "active_files" in data:
                        st.session_state["active_files"] = data["active_files"]
                    
                    st.rerun()
                else:
                    st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
            except Exception as e:
                st.error(f"Connection Error: {e}")

    # Display Active Files
    if has_active_files:
        st.markdown("### 📂 Active Documents")
        for f in st.session_state["active_files"]:
            st.markdown(f"- 📄 `{f}`")
            
        if st.button("Clear Knowledge Base", type="primary"):
            try:
                requests.post(f"{BACKEND_URL}/reset")
                st.session_state["active_files"] = []
                st.rerun()
            except Exception as e:
                st.error(f"Error resetting: {e}")

# Chat Interface
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    avatar = "🧑‍💻" if message["role"] == "user" else "🤖"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

# Chat Input
if prompt := st.chat_input("Ask something about your document..."):
    # Display user message
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Get answer from backend
    if "active_files" not in st.session_state or not st.session_state["active_files"]:
        response_text = "⚠️ Please upload a document first to start chatting."
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(response_text)
        st.session_state.messages.append({"role": "assistant", "content": response_text})
    else:
        with st.chat_message("assistant", avatar="🤖"):
            message_placeholder = st.empty()
            message_placeholder.markdown("**Thinking...** ⏳")
            
            try:
                # Prepare history (last 10 messages excluding current one)
                # We exclude the last one because we just appended it above as the current prompt.
                history_to_send = st.session_state.messages[:-1] 
                
                response = requests.post(
                    f"{BACKEND_URL}/chat", 
                    json={
                        "question": prompt,
                        "chat_history": history_to_send
                    }
                )
                if response.status_code == 200:
                    answer = response.json().get("answer", "No answer found.")
                    message_placeholder.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                else:
                    error_msg = f"Error: {response.json().get('detail', 'Unknown error')}"
                    message_placeholder.markdown(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
            except Exception as e:
                error_msg = f"Connection Error: {e}"
                message_placeholder.markdown(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})

