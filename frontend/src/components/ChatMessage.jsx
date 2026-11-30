import { FileText, Sparkles } from 'lucide-react'
import { cleanDisplayText, displayFilename } from '../displayText.js'

export default function ChatMessage({ message }) {
  const isAssistant = message.role === 'assistant'
  return (
    <article className={`message ${isAssistant ? 'assistant-message' : 'user-message'}`}>
      <div className="message-avatar" aria-hidden="true">{isAssistant ? <Sparkles size={16} /> : 'Y'}</div>
      <div className="message-content">
        <div className="message-byline">{isAssistant ? 'FIELDNOTE' : 'YOU'}<time>{new Date(message.createdAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</time></div>
        <p>{cleanDisplayText(message.content)}</p>
        {/* {message.sources?.length > 0 && <div className="source-list"><span className="source-label">SOURCES</span>{message.sources.map((source, index) => <details className="source-citation" key={`${source.document_id}-${source.page}-${index}`}>
          <summary><FileText size={14} /><span>{displayFilename(source.filename)}</span><b>p. {source.page}</b></summary><blockquote>{cleanDisplayText(source.excerpt)}</blockquote>
        </details>)}</div>} */}
      </div>
    </article>
  )
}