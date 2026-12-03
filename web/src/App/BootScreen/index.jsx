import { RefreshCw, Zap } from 'lucide-react'
import styles from '../styles.module.css'

export default function BootScreen({ connection, onRetry }) {
  const offline = connection === 'offline'

  return (
    <div className={styles.bootScreen}>
      <span className={`${styles.brandMark} ${styles.brandMarkLarge}`}>
        <Zap size={28} />
      </span>
      <h1>OTP Bot</h1>
      <p>
        {offline
          ? 'Não foi possível falar com a API Python. Rode python web_server.py.'
          : 'Conectando à API Python…'}
      </p>
      <span className="button-spinner" />
      <button
        type="button"
        className="button button--secondary"
        onClick={onRetry}
      >
        <RefreshCw size={16} />
        Tentar novamente
      </button>
    </div>
  )
}
