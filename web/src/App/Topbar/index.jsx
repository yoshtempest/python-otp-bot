import { SlidersHorizontal, Zap } from 'lucide-react'
import { ORB_TONE } from '../constants'
import styles from '../styles.module.css'

const TABS = [
  { key: 'control', label: 'Controle', Icon: Zap },
  { key: 'calibration', label: 'Calibração', Icon: SlidersHorizontal },
]

export default function Topbar({
  tab,
  onTabChange,
  statusText,
  connectionLabel,
  tone,
  missingCount,
}) {
  return (
    <header className={styles.topbar}>
      <div className={styles.brand}>
        <span className={styles.brandMark}>
          <Zap size={21} />
        </span>
        <div className={styles.brandText}>
          <h1>OTP Bot</h1>
          <span>Python + React</span>
        </div>
      </div>

      <nav className={styles.tabs} role="tablist" aria-label="Seções">
        {TABS.map(({ key, label, Icon }) => (
          <button
            type="button"
            role="tab"
            key={key}
            aria-selected={tab === key}
            className={`${styles.tab} ${tab === key ? styles.isActive : ''}`}
            onClick={() => onTabChange(key)}
          >
            <Icon size={16} />
            {label}
            {key === 'calibration' && missingCount ? (
              <span className={styles.tabBadge}>{missingCount}</span>
            ) : null}
          </button>
        ))}
      </nav>

      <div className={styles.connection}>
        <span className={`${styles.statusOrb} ${ORB_TONE[tone]}`} />
        <div className={styles.connectionText}>
          <strong>{statusText}</strong>
          <span>{connectionLabel}</span>
        </div>
      </div>
    </header>
  )
}
