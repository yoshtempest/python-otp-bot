import { AlertIcon, CheckIcon, CloseIcon, CrosshairIcon } from '../../icons'
import styles from './styles.module.css'

const TONE_ICON = {
  success: CheckIcon,
  error: AlertIcon,
  info: AlertIcon,
}

const TONE_CLASS = {
  success: styles.toastSuccess,
  error: styles.toastError,
  info: styles.toastInfo,
}

export function Toast({ toast, onClose }) {
  if (!toast) return null
  const Icon = TONE_ICON[toast.tone] ?? AlertIcon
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
        <CloseIcon size={15} />
      </button>
    </div>
  )
}

export function HintOverlay({ text }) {
  if (!text) return null
  return (
    <div className={styles.hintOverlay} role="status" aria-live="assertive">
      <div className={styles.hintOverlayCard}>
        <div className={styles.hintOverlayPulse}>
          <CrosshairIcon size={30} />
        </div>
        <strong>Aguardando seleção</strong>
        <p>{text}</p>
        <span className={styles.hintOverlaySpinner} aria-hidden="true" />
      </div>
    </div>
  )
}
