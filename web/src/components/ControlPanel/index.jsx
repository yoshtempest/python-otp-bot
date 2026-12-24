import LogPanel from '../LogPanel'
import ControlsCard from './ControlsCard'
import BobbyDatasetCard from './BobbyDatasetCard'
import CrazyCard from './CrazyCard'
import KeysCard from './KeysCard'
import MimicCard from './MimicCard'
import ModeCard from './ModeCard'
import MusicCard from './MusicCard'
import PointsCard from './PointsCard'
import ReactionsCard from './ReactionsCard'
import styles from './styles.module.css'

export default function ControlPanel({
  state,
  busy,
  onToggleMode,
  onAddKeys,
  onRemoveKey,
  onSetLoopInterval,
  onSetMimic,
  onDeleteMimicRecording,
  onPickMimicReaction,
  onRemoveMimicReaction,
  onSetCrazyRules,
  onPickPoint,
  onRemovePoint,
  onStart,
  onStop,
  onToggle,
  logText,
  connected,
  onClearLog,
  onOpenCalibration,
  onRefresh,
  showToast,
  onPickMusic,
  onClearMusic,
}) {
  return (
    <div className={styles.controlView}>
      <ModeCard state={state} busy={busy} onToggleMode={onToggleMode} />
      <MusicCard
        state={state}
        busy={busy}
        onPickMusic={onPickMusic}
        onClearMusic={onClearMusic}
      />
      <MimicCard
        state={state}
        busy={busy}
        onSetMimic={onSetMimic}
        onDeleteRecording={onDeleteMimicRecording}
        onRefresh={onRefresh}
      />
      <ReactionsCard
        state={state}
        busy={busy}
        onPick={onPickMimicReaction}
        onRemove={onRemoveMimicReaction}
      />

      <BobbyDatasetCard busy={busy} showToast={showToast} />
      <CrazyCard
        state={state}
        busy={busy}
        onSetCrazyRules={onSetCrazyRules}
      />
      <div className={styles.triGrid}>
        <KeysCard
          state={state}
          busy={busy}
          onAddKeys={onAddKeys}
          onRemoveKey={onRemoveKey}
          onSetLoopInterval={onSetLoopInterval}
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
