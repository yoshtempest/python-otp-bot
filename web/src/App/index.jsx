import CalibrationPanel from '../components/CalibrationPanel'
import ControlPanel from '../components/ControlPanel'
import { HintOverlay, Toast } from '../components/Overlays'
import BootScreen from './BootScreen'
import Footer from './Footer'
import ProfileBar from './ProfileBar'
import Topbar from './Topbar'
import { useAppController } from './functions/useAppController'
import { useControlActions } from './functions/useControlActions'
import styles from './styles.module.css'

export default function App() {
  const app = useAppController()
  const { state, connection, logText, tab, busy, toast, hint } = app
  const actions = useControlActions(app)

  if (!state) {
    return <BootScreen connection={connection} onRetry={app.refresh} />
  }

  const missing = state.calibration?.missing ?? []
  const tone =
    connection === 'offline'
      ? 'offline'
      : state.status.active
        ? 'active'
        : state.status.running
          ? 'paused'
          : 'idle'
  const connectionLabel =
    connection === 'online'
      ? 'Conectado em tempo real'
      : connection === 'offline'
        ? 'Reconectando…'
        : 'Conectando…'

  return (
    <div className={styles.appShell}>
      <div className={`${styles.ambient} ${styles.ambientOne}`} aria-hidden="true" />
      <div className={`${styles.ambient} ${styles.ambientTwo}`} aria-hidden="true" />

      <Topbar
        tab={tab}
        onTabChange={app.setTab}
        statusText={state.status.text}
        connectionLabel={connectionLabel}
        tone={tone}
        missingCount={missing.length}
      />

      <ProfileBar
        profile={state.profile}
        busy={busy}
        onUpdateNickname={actions.updateNickname}
        onUpdateAvatar={actions.updateAvatar}
        showToast={app.showToast}
      />

      <main className={styles.page}>
        {tab === 'control' ? (
          <ControlPanel
            state={state}
            busy={busy}
            onToggleMode={actions.toggleMode}
            onAddKeys={actions.addKeys}
            onRemoveKey={actions.removeKey}
            onSetLoopInterval={actions.setLoopInterval}
            onSetMimic={actions.setMimic}
            onDeleteMimicRecording={actions.deleteMimicRecording}
            onPickMimicReaction={actions.pickMimicReaction}
            onRemoveMimicReaction={actions.removeMimicReaction}
            onSetCrazyRules={actions.setCrazyRules}
            onPickPoint={actions.pickPoint}
            onRemovePoint={actions.removePoint}
            onStart={actions.start}
            onStop={actions.stop}
            onToggle={actions.toggle}
            logText={logText}
            connected={connection === 'online'}
            onClearLog={() => app.setLogText('')}
            onOpenCalibration={() => app.setTab('calibration')}
            onRefresh={app.refresh}
            showToast={app.showToast}
            onPickMusic={actions.pickMusic}
            onClearMusic={actions.clearMusic}
          />
        ) : (
          <CalibrationPanel
            running={state.status.running}
            onRefreshState={app.refresh}
            showToast={app.showToast}
            setHint={app.setHint}
          />
        )}
      </main>

      <Footer />
      <Toast toast={toast} onClose={() => app.setToast(null)} />
      <HintOverlay text={hint} />
    </div>
  )
}
