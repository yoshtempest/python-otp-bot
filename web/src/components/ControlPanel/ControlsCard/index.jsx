import {
  Check,
  ChevronRight,
  Pause,
  Play,
  Skull,
  Square,
  Zap,
} from 'lucide-react'
import { Spinner } from '../../Spinner'
import { RUN_TONE } from '../constants'
import styles from '../styles.module.css'

export default function ControlsCard({
  state,
  busy,
  onStart,
  onStop,
  onToggle,
  onOpenCalibration,
}) {
  const { status, calibration, modes } = state
  const selectedKeys = state.selected_modes ?? [state.selected_mode]
  const selectedModes = modes.filter((mode) => selectedKeys.includes(mode.key))
  const selectedMode = selectedModes[0]
  const isMimic = selectedKeys.includes('mimic')
  const isMegazord = selectedKeys.includes('megazord')
  const isCrazy = selectedKeys.includes('crazy')
  const isMimicLike = isMimic || isMegazord || isCrazy
  const needsCalibration = selectedKeys.some(
    (key) => !['mimic', 'megazord', 'crazy'].includes(key),
  )
  const missing = calibration?.missing ?? []
  const tone = !status.running
    ? 'idle'
    : status.active
      ? 'active'
      : 'paused'

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Zap size={17} />
          </span>
          <div>
            <h2>Execução</h2>
            <p>{isMimicLike && !needsCalibration ? 'F6 inicia/pausa · ESC encerra' : 'F6 ativa/pausa · ESC encerra'}</p>
          </div>
        </div>
      </header>

      <div className={`${styles.runStatus} ${RUN_TONE[tone]}`}>
        <span className={styles.runStatusDot} />
        <div>
          <strong>{status.text}</strong>
          <span>
            {selectedModes.length > 1
              ? `${selectedModes.length} modos: ${selectedModes.map((mode) => mode.label).join(' + ')}`
              : selectedMode?.label}
          </span>
        </div>
      </div>

      <div className={styles.controlsStack}>
        {status.running ? (
          <>
            <button
              type="button"
              className={`button button--primary ${styles.buttonFull}`}
              onClick={onToggle}
              disabled={busy === 'toggle' || busy === 'stop'}
            >
              {busy === 'toggle' ? (
                <Spinner />
              ) : status.active ? (
                <Pause size={17} />
              ) : (
                <Play size={17} />
              )}
              {status.active
                ? 'Pausar bot'
                : selectedModes.length > 1
                  ? 'Ativar modos'
                  : isMegazord
                    ? 'Iniciar Megazord'
                    : isCrazy
                      ? 'Iniciar Crazy'
                      : isMimic
                        ? state.mimic?.action === 'play'
                          ? 'Reproduzir gravação'
                          : 'Iniciar gravação'
                        : 'Ativar bot'}
            </button>
            <button
              type="button"
              className={`button ${styles.buttonDanger} ${styles.buttonFull}`}
              onClick={onStop}
              disabled={busy === 'stop' || busy === 'toggle'}
            >
              {busy === 'stop' ? <Spinner /> : <Square size={17} />}
              Parar e encerrar thread
            </button>
          </>
        ) : (
          <button
            type="button"
            className={`button button--primary ${styles.buttonFull}`}
            onClick={onStart}
            disabled={busy === 'start'}
          >
            {busy === 'start' ? <Spinner /> : <Play size={17} />}
            Iniciar bot
          </button>
        )}
      </div>

      <div className={styles.metaGrid}>
        <div className={styles.metaItem}>
          <span>Teclas</span>
          <strong>{state.attack_keys.length}</strong>
        </div>
        <div className={styles.metaItem}>
          <span>Pontos</span>
          <strong>{state.capture_points.length}</strong>
        </div>
        <div className={styles.metaItem}>
          <span>Calibração</span>
          <strong>
            {calibration ? `${calibration.required_total - missing.length}/${calibration.required_total}` : '—'}
          </strong>
        </div>
      </div>

      {!needsCalibration ? (
        <div className={styles.calibrationOk}>
          <Check size={17} />
          O mímico não usa calibração
        </div>
      ) : missing.length ? (
        <button
          type="button"
          className={styles.calibrationAlert}
          onClick={onOpenCalibration}
        >
          <span className={styles.calibrationAlertIcon}>
            <Skull size={18} />
          </span>
          <span className={styles.calibrationAlertText}>
            <strong>Calibração incompleta</strong>
            <span>{missing.length} exemplo(s) obrigatório(s) faltando</span>
          </span>
          <ChevronRight size={17} />
        </button>
      ) : (
        <div className={styles.calibrationOk}>
          <Check size={17} />
          Calibração obrigatória completa
        </div>
      )}
    </section>
  )
}
