import { useState } from 'react'
import {
  BoltIcon,
  BoxIcon,
  CheckIcon,
  ChevronRightIcon,
  CrosshairIcon,
  KeyboardIcon,
  MouseIcon,
  PauseIcon,
  PlayIcon,
  PlusIcon,
  SkullIcon,
  SlidersIcon,
  StopIcon,
  TrashIcon,
} from '../../icons'
import LogPanel from '../LogPanel'
import styles from './styles.module.css'

const CAPABILITY_BADGES = [
  { key: 'mouse', label: 'observa mouse', Icon: MouseIcon },
  { key: 'clicks', label: 'cliques', Icon: BoltIcon },
  { key: 'loot', label: 'loot', Icon: BoxIcon },
  { key: 'death', label: 'morte', Icon: SkullIcon },
  { key: 'target', label: 'marcador', Icon: CrosshairIcon },
]

const RUN_TONE = {
  active: styles.runStatusActive,
  paused: styles.runStatusPaused,
  idle: '',
}

function Spinner() {
  return <span className="button-spinner" aria-hidden="true" />
}

function ModeCard({ state, busy, onSelectMode }) {
  const running = state.status.running
  const selectedMode = state.modes.find(
    (mode) => mode.key === state.selected_mode,
  )

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <SlidersIcon size={17} />
          </span>
          <div>
            <h2>Modo de operação</h2>
            <p>
              {selectedMode
                ? `Selecionado: ${selectedMode.label}`
                : 'Escolha como o bot deve agir'}
            </p>
          </div>
        </div>
        <span className="pill pill--muted">
          {state.modes.length} modos
        </span>
      </header>

      <div className={styles.modeGrid}>
        {state.modes.map((mode) => {
          const selected = mode.key === state.selected_mode
          const activeBadges = CAPABILITY_BADGES.filter(
            (badge) => mode.capabilities?.[badge.key],
          )
          return (
            <button
              type="button"
              key={mode.key}
              className={`${styles.modeOption} ${selected ? styles.isSelected : ''}`}
              onClick={() => onSelectMode(mode.key)}
              disabled={running || busy === 'mode'}
              aria-pressed={selected}
            >
              <span className={styles.modeOptionTop}>
                <span className={styles.modeRadio} aria-hidden="true" />
                <span className={styles.modeOptionLabel}>{mode.label}</span>
              </span>
              <span className={styles.modeOptionDescription}>{mode.description}</span>
              <span className={styles.modeOptionBadges}>
                {activeBadges.length ? (
                  activeBadges.map(({ key, label, Icon }) => (
                    <span className={styles.capability} key={key}>
                      <Icon size={12} />
                      {label}
                    </span>
                  ))
                ) : (
                  <span className={`${styles.capability} ${styles.capabilityGhost}`}>
                    <KeyboardIcon size={12} />
                    somente teclas
                  </span>
                )}
              </span>
            </button>
          )
        })}
      </div>
      {running ? (
        <p className="card__footnote">
          Pare o bot para trocar o modo ou editar teclas e pontos.
        </p>
      ) : null}
    </section>
  )
}

function KeysCard({ state, busy, onAddKeys, onRemoveKey }) {
  const [draft, setDraft] = useState('')
  const running = state.status.running
  const keys = state.attack_keys

  const submit = async (event) => {
    event.preventDefault()
    if (!draft.trim()) return
    const result = await onAddKeys(draft)
    if (result) setDraft('')
  }

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <KeyboardIcon size={17} />
          </span>
          <div>
            <h2>Teclas de ataque</h2>
            <p>Enviadas em sequência durante o combate</p>
          </div>
        </div>
        <span className="pill pill--muted">{keys.length}</span>
      </header>

      <div className={styles.keyChips} aria-label="Teclas em uso">
        {keys.map((key) => (
          <span className={styles.keyChip} key={key}>
            <kbd>{key}</kbd>
            <button
              type="button"
              onClick={() => onRemoveKey(key)}
              disabled={running || keys.length <= 1 || busy === 'keys'}
              title={
                keys.length <= 1
                  ? 'Sempre resta pelo menos uma tecla'
                  : `Remover ${key}`
              }
              aria-label={`Remover a tecla ${key}`}
            >
              <TrashIcon size={13} />
            </button>
          </span>
        ))}
      </div>

      <form className={styles.inlineForm} onSubmit={submit}>
        <input
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="u i o p"
          spellCheck="false"
          autoComplete="off"
          disabled={running || busy === 'keys'}
          aria-label="Novas teclas"
        />
        <button
          type="submit"
          className="button button--secondary"
          disabled={running || busy === 'keys' || !draft.trim()}
        >
          {busy === 'keys' ? <Spinner /> : <PlusIcon size={16} />}
          Adicionar
        </button>
      </form>

      <p className="card__footnote">
        Separe por espaço, vírgula ou +. Nomes como <code>space</code>,{' '}
        <code>enter</code> e <code>f1</code> também funcionam.
      </p>
    </section>
  )
}

function PointsCard({ state, busy, onPickPoint, onRemovePoint }) {
  const running = state.status.running
  const points = state.capture_points
  const max = state.capture_points_max
  const full = points.length >= max

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <CrosshairIcon size={17} />
          </span>
          <div>
            <h2>Pontos de clique</h2>
            <p>Locais usados na coleta de loot</p>
          </div>
        </div>
        <span className={`pill ${full ? styles.pillWarning : 'pill--muted'}`}>
          {points.length}/{max}
        </span>
      </header>

      <div className={styles.pointListShell}>
        {points.length ? (
          <ol className={styles.pointList}>
            {points.map(([x, y], index) => (
              <li className={styles.pointRow} key={`${x}-${y}-${index}`}>
                <span className={styles.pointRowIndex}>
                  {String(index + 1).padStart(2, '0')}
                </span>
                <span className={styles.pointRowCoord}>
                  x <strong>{x}</strong>
                  <span className={styles.pointRowSep}>·</span>y <strong>{y}</strong>
                </span>
                <button
                  type="button"
                  className={`icon-button ${styles.iconButtonDanger}`}
                  onClick={() => onRemovePoint(index)}
                  disabled={running || busy === 'point'}
                  title="Remover ponto"
                  aria-label={`Remover ponto ${index + 1}`}
                >
                  <TrashIcon size={15} />
                </button>
              </li>
            ))}
          </ol>
        ) : (
          <div className={styles.emptyState}>
            <CrosshairIcon size={22} />
            <span>Nenhum ponto marcado ainda.</span>
          </div>
        )}
      </div>

      <button
        type="button"
        className={`button button--secondary ${styles.buttonFull}`}
        onClick={onPickPoint}
        disabled={running || full || busy === 'point'}
      >
        {busy === 'point' ? <Spinner /> : <PlusIcon size={16} />}
        {full ? 'Limite atingido' : 'Adicionar ponto na tela'}
      </button>

      <p className="card__footnote">
        O navegador é minimizado e o próximo clique esquerdo vira um ponto.
      </p>
    </section>
  )
}

function ControlsCard({ state, busy, onStart, onStop, onToggle, onOpenCalibration }) {
  const { status, calibration, modes } = state
  const selectedMode = modes.find((mode) => mode.key === state.selected_mode)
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
            <BoltIcon size={17} />
          </span>
          <div>
            <h2>Execução</h2>
            <p>F6 ativa/pausa · ESC encerra</p>
          </div>
        </div>
      </header>

      <div className={`${styles.runStatus} ${RUN_TONE[tone]}`}>
        <span className={styles.runStatusDot} />
        <div>
          <strong>{status.text}</strong>
          <span>{selectedMode?.label}</span>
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
                <PauseIcon size={17} />
              ) : (
                <PlayIcon size={17} />
              )}
              {status.active ? 'Pausar bot' : 'Ativar bot'}
            </button>
            <button
              type="button"
              className={`button ${styles.buttonDanger} ${styles.buttonFull}`}
              onClick={onStop}
              disabled={busy === 'stop' || busy === 'toggle'}
            >
              {busy === 'stop' ? <Spinner /> : <StopIcon size={17} />}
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
            {busy === 'start' ? <Spinner /> : <PlayIcon size={17} />}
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

      {missing.length ? (
        <button
          type="button"
          className={styles.calibrationAlert}
          onClick={onOpenCalibration}
        >
          <span className={styles.calibrationAlertIcon}>
            <SkullIcon size={18} />
          </span>
          <span className={styles.calibrationAlertText}>
            <strong>Calibração incompleta</strong>
            <span>{missing.length} exemplo(s) obrigatório(s) faltando</span>
          </span>
          <ChevronRightIcon size={17} />
        </button>
      ) : (
        <div className={styles.calibrationOk}>
          <CheckIcon size={17} />
          Calibração obrigatória completa
        </div>
      )}
    </section>
  )
}

export default function ControlPanel(props) {
  const {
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
  } = props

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
