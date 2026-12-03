import { Crosshair } from 'lucide-react'
import styles from '../styles.module.css'

export default function HintOverlay({ text }) {
  if (!text) return null
  return (
    <div className={styles.hintOverlay} role="status" aria-live="assertive">
      <div className={styles.hintOverlayCard}>
        <div className={styles.hintOverlayPulse}>
          <Crosshair size={30} />
        </div>
        <strong>Aguardando seleção</strong>
        <p>{text}</p>
        <span className={styles.hintOverlaySpinner} aria-hidden="true" />
      </div>
    </div>
  )
}
