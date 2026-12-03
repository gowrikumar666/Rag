import { FileText, Trash2 } from 'lucide-react'
import { displayFilename } from '../displayText.js'

export default function DocumentItem({ document, selected, onSelect, onDelete }) {
  const filename = displayFilename(document.filename)
  return (
    <article className="document-item">
      <input className="document-select" type="checkbox" checked={selected} onChange={() => onSelect(document.id)} aria-label={`Use ${filename} in chat`} />
      <div className="document-icon"><FileText size={17} /></div>
      <div className="document-meta"><strong title={filename}>{filename}</strong><span>{document.page_count} {document.page_count === 1 ? 'page' : 'pages'} · {document.chunk_count} chunks</span></div>
      <button className="delete-button" type="button" onClick={() => onDelete(document)} title={`Remove ${filename}`} aria-label={`Remove ${filename}`}><Trash2 size={15} /></button>
    </article>
  )
}