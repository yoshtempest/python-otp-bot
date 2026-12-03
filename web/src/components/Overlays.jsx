import { AlertIcon, CheckIcon, CloseIcon, CrosshairIcon } from '../icons'

const TONE_ICON = {
  success: CheckIcon,
  error: AlertIcon,
  info: AlertIcon,
}

export function Toast({ toast, onClose }) {
  if (!toast) return null
  const Icon = TONE_ICON[toast.tone] ?? AlertIcon
  return (
    <div className={`toast toast--${toast.tone}`} role="status" aria-live="polite">
      <span className="toast__icon">
        <Icon size={18} />
      </span>
      <span className="toast__message">{toast.message}</span>
      <button
        type="button"
        className="toast__close"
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
    <div className="hint-overlay" role="status" aria-live="assertive">
      <div className="hint-overlay__card">
        <div className="hint-overlay__pulse">
          <CrosshairIcon size={30} />
        </div>
        <strong>Aguardando seleção</strong>
        <p>{text}</p>
        <span className="hint-overlay__spinner" aria-hidden="true" />
      </div>
    </div>
  )
}
