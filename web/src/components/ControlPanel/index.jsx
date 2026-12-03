import LogPanel from '../LogPanel'
import ControlsCard from './ControlsCard'
import KeysCard from './KeysCard'
import ModeCard from './ModeCard'
import PointsCard from './PointsCard'
import styles from './styles.module.css'

export default function ControlPanel({
  state,
  busy,
  onSelectMode,
  onAddKeys,
  onRemoveKey,
  onPickPoint,
  onRemovePoint,
  onStart,
  onStop,
  onToggle,
  logText,
  connected,
  onClearLog,
  onOpenCalibration,
}) {
  return (
    <div className={styles.controlView}>
      <ModeCard state={state} busy={busy} onSelectMode={onSelectMode} />
      <div className={styles.triGrid}>
        <KeysCard
          state={state}
          busy={busy}
          onAddKeys={onAddKeys}
          onRemoveKey={onRemoveKey}
        />
        <PointsCard
          state={state}
          busy={busy}
          onPickPoint={onPickPoint}
          onRemovePoint={onRemovePoint}
        />
        <ControlsCard
          state={state}
          busy={busy}
          onStart={onStart}
          onStop={onStop}
          onToggle={onToggle}
          onOpenCalibration={onOpenCalibration}
        />
      </div>
      <LogPanel
        text={logText}
        connected={connected}
        onClear={onClearLog}
      />
    </div>
  )
}
