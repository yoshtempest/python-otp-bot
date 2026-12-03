import { Check, TriangleAlert, X } from 'lucide-react'
import styles from '../styles.module.css'

const TONE_ICON = {
  success: Check,
  error: TriangleAlert,
  info: TriangleAlert,
}

const TONE_CLASS = {
  success: styles.toastSuccess,
  error: styles.toastError,
  info: styles.toastInfo,
}

export default function Toast({ toast, onClose }) {
  if (!toast) return null
  const Icon = TONE_ICON[toast.tone] ?? TriangleAlert
  return (
    <div
      className={`${styles.toast} ${TONE_CLASS[toast.tone] ?? ''}`}
      role="status"
      aria-live="polite"
    >
      <span className={styles.toastIcon}>
        <Icon size={18} />
      </span>
      <span className={styles.toastMessage}>{toast.message}</span>
      <button
        type="button"
        className={styles.toastClose}
        onClick={onClose}
        aria-label="Fechar aviso"
      >
        <X size={15} />
      </button>
    </div>
  )
}
