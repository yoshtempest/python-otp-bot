import { Download, RefreshCw, Trash2 } from 'lucide-react'
import styles from '../styles.module.css'

export default function LogToolbar({
  connected,
  hasText,
  onScrollEnd,
  onDownload,
  onClear,
}) {
  return (
    <div className={styles.logCardTools}>
      <span className={`${styles.livePill} ${connected ? styles.isLive : ''}`}>
        <span className={styles.livePillDot} />
        {connected ? 'ao vivo' : 'offline'}
      </span>
      <button
        type="button"
        className="icon-button"
        onClick={onScrollEnd}
        title="Rolar para o fim"
        aria-label="Rolar para o fim"
      >
        <RefreshCw size={16} />
      </button>
      <button
        type="button"
        className="icon-button"
        onClick={onDownload}
        title="Baixar log"
        aria-label="Baixar log"
        disabled={!hasText}
      >
        <Download size={16} />
      </button>
      <button
        type="button"
        className="icon-button"
        onClick={onClear}
        title="Limpar log"
        aria-label="Limpar log"
        disabled={!hasText}
      >
        <Trash2 size={16} />
      </button>
    </div>
  )
}
