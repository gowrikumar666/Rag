import { useEffect, useRef, useState } from 'react'
import { ArrowUp, BookOpen, Check, CircleAlert, FileText, LoaderCircle, Menu, MessageSquareText, Plus, ShieldCheck, Sparkles, Upload, X } from 'lucide-react'
import ChatMessage from './components/ChatMessage.jsx'
import DocumentItem from './components/DocumentItem.jsx'
import './App.css'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '')
const HISTORY_KEY = 'company-rag-chat-history'

async function request(path, options) {
  let response
  try { response = await fetch(`${API_BASE_URL}${path}`, options) }
  catch { throw new Error('Cannot reach the API. Check that the FastAPI server is running.') }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    throw new Error(payload.detail || `Request failed (${response.status}).`)
  }
  return response.status === 204 ? null : response.json()
}

function readHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]') }
  catch { return [] }
}

function App() {
  const [documents, setDocuments] = useState([])
  const [selectedDocumentIds, setSelectedDocumentIds] = useState([])
  const [messages, setMessages] = useState(readHistory)
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [apiOnline, setApiOnline] = useState(false)
  const [showDocuments, setShowDocuments] = useState(false)
  const [dragging, setDragging] = useState(false)
  const fileInput = useRef(null)
  const chatEnd = useRef(null)

  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(messages))
  }, [messages])
  useEffect(() => {
    let active = true
    Promise.all([request('/api/health'), request('/api/documents')]).then(([, result]) => {
      if (active) { setApiOnline(true); setDocuments(result.documents); setSelectedDocumentIds(result.documents.map((document) => document.id)); setError('') }
    }).catch((requestError) => {
      if (active) { setApiOnline(false); setError(requestError.message) }
    })
    return () => { active = false }
  }, [])
  useEffect(() => {
    chatEnd.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, loading])

  async function uploadFile(file) {
    if (!file) return
    setError('')
    if (!file.name.toLowerCase().endsWith('.pdf')) return setError('Choose a PDF document to upload.')
    if (file.size > 20 * 1024 * 1024) return setError('This file is larger than the 20 MB upload limit.')
    const formData = new FormData()
    formData.append('file', file)
    setUploading(true)
    try {
      const added = await request('/api/documents', { method: 'POST', body: formData })
      setDocuments((current) => [added, ...current])
      setSelectedDocumentIds((current) => [...new Set([...current, added.id])])
      setShowDocuments(true)
    } catch (requestError) { setError(requestError.message) }
    finally { setUploading(false); if (fileInput.current) fileInput.current.value = '' }
  }

  async function deleteDocument(document) {
    if (!window.confirm(`Remove ${document.filename} and its indexed chunks?`)) return
    setError('')
    try {
      await request(`/api/documents/${encodeURIComponent(document.id)}`, { method: 'DELETE' })
      setDocuments((current) => current.filter((item) => item.id !== document.id))
      setSelectedDocumentIds((current) => current.filter((id) => id !== document.id))
    } catch (requestError) { setError(requestError.message) }
  }

  function toggleDocument(documentId) {
    setSelectedDocumentIds((current) => current.includes(documentId)
      ? current.filter((id) => id !== documentId)
      : [...current, documentId])
  }

  async function sendMessage(event) {
    event?.preventDefault()
    const text = question.trim()
    if (!text || loading) return
    setQuestion('')
    setError('')
    setMessages((current) => [...current, { id: crypto.randomUUID(), role: 'user', content: text, createdAt: Date.now() }])
    setLoading(true)
    try {
      const result = await request('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: text, document_ids: selectedDocumentIds }) })
      setMessages((current) => [...current, { id: crypto.randomUUID(), role: 'assistant', content: result.answer, sources: result.sources, createdAt: Date.now() }])
    } catch (requestError) { setError(requestError.message) }
    finally { setLoading(false) }
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    uploadFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="app-shell" onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false) }} onDrop={handleDrop}>
      <header className="topbar">
        <a className="brand" href="#home" aria-label="Company knowledge home"><span className="brand-mark"><BookOpen size={19} /></span><span className="brand-name">FIELDNOTE<span> / COMPANY KNOWLEDGE</span></span></a>
        <div className="topbar-actions"><span className={`connection ${apiOnline ? 'is-online' : ''}`}><span />{apiOnline ? 'Workspace online' : 'API unavailable'}</span>
          <button className="icon-button mobile-doc-toggle" type="button" title="Toggle documents" aria-label="Toggle documents" onClick={() => setShowDocuments((shown) => !shown)}><Menu size={19} /></button>
          <button className="clear-button" type="button" onClick={() => { setMessages([]); setError('') }} disabled={!messages.length} title="Clear conversation"><Plus size={15} /> New chat</button>
        </div>
      </header>
      <div className={`workspace ${showDocuments ? 'documents-open' : ''}`}>
        <aside className="library-panel">
          <div className="panel-heading"><div><span className="eyebrow">YOUR LIBRARY</span><h2>Documents</h2></div><span className="document-count">{documents.length.toString().padStart(2, '0')}</span></div>
          <button className={`upload-zone ${dragging ? 'is-dragging' : ''}`} type="button" onClick={() => fileInput.current?.click()} disabled={uploading}>
            {uploading ? <LoaderCircle className="spin" size={21} /> : <Upload size={20} />}
            <span><strong>{uploading ? 'Indexing PDF…' : 'Add a document'}</strong><small>{uploading ? 'Extracting pages and creating embeddings' : 'PDF only · up to 20 MB'}</small></span>
            <input ref={fileInput} type="file" accept="application/pdf,.pdf" hidden onChange={(event) => uploadFile(event.target.files?.[0])} />
          </button>
          <div className="library-list-heading"><span>{selectedDocumentIds.length} SELECTED</span><button type="button" onClick={() => setSelectedDocumentIds(selectedDocumentIds.length === documents.length ? [] : documents.map((document) => document.id))} disabled={!documents.length}>{selectedDocumentIds.length === documents.length ? 'Clear' : 'Select all'}</button></div>
          <div className="document-list">{documents.map((document) => <DocumentItem key={document.id} document={document} selected={selectedDocumentIds.includes(document.id)} onSelect={toggleDocument} onDelete={deleteDocument} />)}
            {!documents.length && <div className="library-empty"><FileText size={22} /><p>No documents yet</p><span>Upload a company PDF to start asking questions.</span></div>}
          </div>
          <div className="privacy-note"><ShieldCheck size={16} /><span>Indexed content is scoped to this workspace. API keys remain on the server.</span></div>
        </aside>
        <main className="chat-panel" id="home">
          <div className="chat-header"><div className="chat-title-icon"><MessageSquareText size={20} /></div><div><span className="eyebrow">ASK YOUR SOURCES</span><h1>Company knowledge</h1></div><div className="indexed-indicator"><span />{documents.length} {documents.length === 1 ? 'source' : 'sources'}</div></div>
          {error && <div className="alert" role="alert"><CircleAlert size={17} /><span>{error}</span><button type="button" onClick={() => setError('')} aria-label="Dismiss error"><X size={16} /></button></div>}
          <section className="conversation" aria-live="polite" aria-label="Conversation">
            {!messages.length ? <div className="welcome-state"><div className="welcome-mark"><Sparkles size={23} /></div><span className="eyebrow">A CLEARER WAY TO FIND THINGS</span>
              <h2>Ask what your<br /><em>documents know.</em></h2><p>Answers are grounded in your uploaded company PDFs, with the page references to check them.</p>
              {documents.length ? <div className="suggested-prompts"><span>TRY ASKING</span>{['What are the key policies?', 'Summarize the latest document', 'What deadlines are mentioned?'].map((suggestion) => <button type="button" key={suggestion} onClick={() => setQuestion(suggestion)}>{suggestion}<ArrowUp size={14} /></button>)}</div> : <div className="first-upload"><Upload size={16} /><span>Add a PDF from the library to begin.</span></div>}
            </div> : <div className="message-list">{messages.map((message) => <ChatMessage key={message.id} message={message} />)}
              {loading && <div className="typing-indicator"><span /><span /><span /><small>Searching your documents</small></div>}<div ref={chatEnd} />
            </div>}
          </section>
          <form className="composer" onSubmit={sendMessage}>
            <textarea aria-label="Ask a question about your documents" placeholder={!documents.length ? 'Upload a document to get started…' : selectedDocumentIds.length ? 'Ask a question about selected documents…' : 'Select a document to ask a question…'} value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); sendMessage() } }} maxLength={4000} rows={1} disabled={!apiOnline || !selectedDocumentIds.length || loading} />
            <div className="composer-footer"><span><Check size={13} /> Answers cite their sources</span><button className="send-button" type="submit" aria-label="Send question" disabled={!apiOnline || !selectedDocumentIds.length || !question.trim() || loading}>{loading ? <LoaderCircle className="spin" size={17} /> : <ArrowUp size={18} />}</button></div>
          </form>
          <p className="disclaimer">AI can make mistakes. Verify important information against the cited document.</p>
        </main>
      </div>
      {dragging && <div className="drop-overlay"><div><Upload size={28} /><strong>Drop PDF to add it</strong><span>Up to 20 MB</span></div></div>}
    </div>
  )
}

export default App
