import React, { useState, useEffect, useRef } from 'react';
import { 
  MessageSquare, 
  UploadCloud, 
  FileText, 
  Trash2, 
  Send, 
  Loader2, 
  Sparkles,
  Info
} from 'lucide-react';
import './App.css';

const BACKEND_URL = 'http://localhost:8000';

function App() {
  const [messages, setMessages] = useState([]);
  const [activeFiles, setActiveFiles] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [isThinking, setIsThinking] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  // Auto-scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  // Handle Drag Events
  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  // Handle Drop
  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await uploadFile(e.dataTransfer.files[0]);
    }
  };

  // Handle File Select
  const handleFileSelect = async (e) => {
    if (e.target.files && e.target.files[0]) {
      await uploadFile(e.target.files[0]);
    }
  };

  // Trigger File Input Click
  const onButtonClick = () => {
    fileInputRef.current.click();
  };

  // Upload File to Backend
  const uploadFile = async (file) => {
    const allowedTypes = ['.pdf', '.docx', '.txt'];
    const fileExtension = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    
    if (!allowedTypes.includes(fileExtension)) {
      alert('Unsupported file format. Please upload PDF, DOCX, or TXT.');
      return;
    }

    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${BACKEND_URL}/upload`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        // Backend returns active_files array
        setActiveFiles(data.active_files || [data.filename]);
        
        // Add a success notification message from the system
        setMessages(prev => [
          ...prev, 
          { 
            role: 'assistant', 
            content: `📂 **Successfully processed ${file.name}.** You can now ask questions about this document!` 
          }
        ]);
      } else {
        const errData = await response.json();
        alert(`Error: ${errData.detail || 'Upload failed'}`);
      }
    } catch (err) {
      alert(`Connection Error: ${err.message}`);
    } finally {
      setIsUploading(false);
    }
  };

  // Reset Vector Store
  const handleReset = async () => {
    if (window.confirm('Are you sure you want to clear the knowledge base? This will delete all uploaded documents.')) {
      try {
        const response = await fetch(`${BACKEND_URL}/reset`, {
          method: 'POST',
        });
        if (response.ok) {
          setActiveFiles([]);
          setMessages([]);
          alert('Knowledge base cleared successfully.');
        } else {
          alert('Failed to clear knowledge base.');
        }
      } catch (err) {
        alert(`Connection Error: ${err.message}`);
      }
    }
  };

  // Submit Chat Query
  const handleSend = async (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isThinking) return;

    const userPrompt = inputValue.trim();
    setInputValue('');
    
    // Add user message locally
    const updatedMessages = [...messages, { role: 'user', content: userPrompt }];
    setMessages(updatedMessages);
    setIsThinking(true);

    try {
      // Prepare history payloads (excluding the user prompt we just added)
      const chatHistory = messages.map(msg => ({
        role: msg.role,
        content: msg.content
      }));

      const response = await fetch(`${BACKEND_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: userPrompt,
          chat_history: chatHistory
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setMessages(prev => [
          ...prev,
          { 
            role: 'assistant', 
            content: data.answer,
            rephrased: data.debug_rephrased_question 
          }
        ]);
      } else {
        const errData = await response.json();
        setMessages(prev => [
          ...prev,
          { role: 'assistant', content: `❌ Error: ${errData.detail || 'Failed to get answer'}` }
        ]);
      }
    } catch (err) {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: `❌ Connection Error: ${err.message}` }
      ]);
    } finally {
      setIsThinking(false);
    }
  };

  // Premium Custom Markdown-like Formatter for rendering text
  const renderFormattedText = (text) => {
    if (!text) return null;

    // Split by code blocks (```code```)
    const blocks = text.split(/```/);
    return blocks.map((block, index) => {
      // Odd indexes are code blocks
      if (index % 2 === 1) {
        // Find language line if present
        const lines = block.split('\n');
        const codeText = lines[0].match(/^[a-zA-Z0-9_-]+$/) ? lines.slice(1).join('\n') : block;
        return (
          <pre key={index} className="code-block">
            <code>{codeText.trim()}</code>
          </pre>
        );
      }

      // Even indexes are standard text. Parse formatting line by line
      const lines = block.split('\n');
      let inList = false;
      const listItems = [];
      const renderedLines = [];

      const flushList = (key) => {
        if (listItems.length > 0) {
          renderedLines.push(
            <ul key={`list-${key}`} style={{ margin: '4px 0', paddingLeft: '20px' }}>
              {[...listItems]}
            </ul>
          );
          listItems.length = 0; // Clear array
        }
      };

      lines.forEach((line, lineIdx) => {
        const isBullet = line.trim().startsWith('*') || line.trim().startsWith('-');
        
        if (isBullet) {
          inList = true;
          const cleanLine = line.trim().substring(1).trim();
          listItems.push(<li key={`li-${lineIdx}`}>{parseInlineFormatting(cleanLine)}</li>);
        } else {
          if (inList) {
            flushList(lineIdx);
            inList = false;
          }
          if (line.trim()) {
            renderedLines.push(
              <p key={`p-${lineIdx}`} style={{ margin: '8px 0' }}>
                {parseInlineFormatting(line)}
              </p>
            );
          }
        }
      });

      // Flush any leftover list at the end
      if (inList) {
        flushList('end');
      }

      return <React.Fragment key={index}>{renderedLines}</React.Fragment>;
    });
  };

  // Parse Bold (**bold**) and Inline Code (`code`)
  const parseInlineFormatting = (text) => {
    // Regex split for bold and inline code
    const parts = text.split(/(\*\*.*?\*\*|`.*?`)/g);
    return parts.map((part, idx) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={idx}>{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return <code key={idx} className="inline-code">{part.slice(1, -1)}</code>;
      }
      return part;
    });
  };

  return (
    <div className="app-container">
      {/* Sidebar Section */}
      <div className="sidebar glass-panel">
        <div className="brand-section">
          <div className="brand-icon">
            <MessageSquare size={24} />
          </div>
          <span className="brand-title">RAG DocuChat</span>
        </div>

        <div className="section-label">Upload Document</div>
        
        {/* File Drag and Drop */}
        <div 
          className={`dropzone ${dragActive ? 'drag-active' : ''}`}
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          onClick={onButtonClick}
        >
          <input 
            type="file" 
            ref={fileInputRef}
            className="hidden-file-input"
            onChange={handleFileSelect}
            accept=".pdf,.docx,.txt"
          />
          {isUploading ? (
            <>
              <Loader2 size={32} className="animate-spin text-blue-500" style={{ color: '#3b82f6' }} />
              <span className="dropzone-text">Uploading & Embedding...</span>
            </>
          ) : (
            <>
              <UploadCloud size={32} style={{ color: '#3b82f6' }} />
              <span className="dropzone-text">Drag & drop or Click to upload</span>
              <span className="dropzone-subtext">Supports PDF, DOCX, TXT</span>
            </>
          )}
        </div>

        <div className="section-label" style={{ marginTop: '12px' }}>Active Documents</div>
        <div className="file-list-container">
          {activeFiles.length === 0 ? (
            <p style={{ fontSize: '12px', color: '#9ca3af', fontStyle: 'italic', margin: 0 }}>
              No active files loaded.
            </p>
          ) : (
            activeFiles.map((file, idx) => (
              <div key={idx} className="file-item">
                <div className="file-info">
                  <FileText size={16} style={{ color: '#3b82f6', flexShrink: 0 }} />
                  <span className="file-name" title={file}>{file}</span>
                </div>
              </div>
            ))
          )}
        </div>

        <button 
          className="clear-db-btn" 
          onClick={handleReset}
          disabled={activeFiles.length === 0}
        >
          <Trash2 size={16} />
          Clear Database
        </button>
      </div>

      {/* Main Chat Pane */}
      <div className="chat-area">
        <div className="chat-header">
          <div className="header-text">
            <h2>AI Assistant</h2>
            <p>
              {activeFiles.length > 0 
                ? `Querying across ${activeFiles.length} file(s)` 
                : 'Upload a document to start querying.'
              }
            </p>
          </div>
        </div>

        {/* Scrollable Conversation */}
        <div className="messages-container">
          {messages.length === 0 ? (
            <div className="welcome-screen">
              <Sparkles size={48} style={{ color: '#10b981', marginBottom: '8px' }} />
              <h1 className="welcome-title">Welcome to RAG DocuChat</h1>
              <p className="welcome-desc">
                This workspace allows you to upload text files (PDF, DOCX, TXT) and interact directly with their contents.
                It uses a multilingual vector index to cross-reference search keywords and provide precise answers from the text.
              </p>
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', background: '#ecfdf5', padding: '10px 16px', borderRadius: '10px', fontSize: '13px', color: '#065f46', border: '1px solid #a7f3d0' }}>
                <Info size={16} style={{ flexShrink: 0 }} />
                <span>Conversational memory is enabled! You can ask follow-up questions.</span>
              </div>
            </div>
          ) : (
            messages.map((msg, index) => (
              <div key={index} className={`message-bubble ${msg.role}`}>
                <div className="message-avatar">
                  {msg.role === 'user' ? '🧑‍💻' : '🤖'}
                </div>
                <div className="message-content">
                  {renderFormattedText(msg.content)}
                  {msg.rephrased && msg.rephrased !== msg.content && (
                    <div className="debug-note">
                      <Sparkles size={12} />
                      Rephrased Query: "{msg.rephrased}"
                    </div>
                  )}
                </div>
              </div>
            ))
          )}

          {isThinking && (
            <div className="message-bubble assistant">
              <div className="message-avatar">🤖</div>
              <div className="message-content">
                <div className="thinking-bubble">
                  <Loader2 size={16} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
                  Thinking...
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar Area */}
        <div className="input-area">
          <form onSubmit={handleSend} className="input-container">
            <input 
              type="text" 
              className="chat-input"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder={activeFiles.length > 0 ? "Ask a question about your documents..." : "Please upload a document to begin..."}
              disabled={activeFiles.length === 0 || isThinking}
            />
            <button 
              type="submit" 
              className="send-btn"
              disabled={!inputValue.trim() || activeFiles.length === 0 || isThinking}
            >
              <Send size={18} />
            </button>
          </form>
        </div>
      </div>

      <style>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        .animate-spin {
          animation: spin 1s linear infinite;
        }
      `}</style>
    </div>
  );
}

export default App;
