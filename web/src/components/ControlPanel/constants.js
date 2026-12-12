import { Box, Crosshair, Mouse, Repeat, Skull, Zap } from 'lucide-react'
import styles from './styles.module.css'

export const CAPABILITY_BADGES = [
  { key: 'mouse', label: 'observa mouse', Icon: Mouse },
  { key: 'clicks', label: 'cliques', Icon: Zap },
  { key: 'loot', label: 'loot', Icon: Box },
  { key: 'death', label: 'morte', Icon: Skull },
  { key: 'target', label: 'marcador', Icon: Crosshair },
  { key: 'mimic', label: 'grava/reproduz', Icon: Repeat },
]

export const RUN_TONE = {
  active: styles.runStatusActive,
  paused: styles.runStatusPaused,
  idle: '',
}
