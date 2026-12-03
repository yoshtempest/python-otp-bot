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
} from '../icons'
import LogPanel from './LogPanel'

const CAPABILITY_BADGES = [
  { key: 'mouse', label: 'observa mouse', Icon: MouseIcon },
  { key: 'clicks', label: 'cliques', Icon: BoltIcon },
  { key: 'loot', label: 'loot', Icon: BoxIcon },
  { key: 'death', label: 'morte', Icon: SkullIcon },
  { key: 'target', label: 'marcador', Icon: CrosshairIcon },
]

function Spinner() {
  return <span className="button-spinner" aria-hidden="true" />
}

function ModeCard({ state, busy, onSelectMode }) {
  const running = state.status.running
  const selectedMode = state.modes.find(
    (mode) => mode.key === state.selected_mode,
  )

  return (
    <section className="card mode-card">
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

      <div className="mode-grid">
        {state.modes.map((mode) => {
          const selected = mode.key === state.selected_mode
          const activeBadges = CAPABILITY_BADGES.filter(
            (badge) => mode.capabilities?.[badge.key],
          )
          return (
            <button
              type="button"
              key={mode.key}
              className={`mode-option ${selected ? 'is-selected' : ''}`}
              onClick={() => onSelectMode(mode.key)}
              disabled={running || busy === 'mode'}
              aria-pressed={selected}
            >
              <span className="mode-option__top">
                <span className="mode-radio" aria-hidden="true" />
                <span className="mode-option__label">{mode.label}</span>
              </span>
              <span className="mode-option__description">{mode.description}</span>
              <span className="mode-option__badges">
                {activeBadges.length ? (
                  activeBadges.map(({ key, label, Icon }) => (
                    <span className="capability" key={key}>
                      <Icon size={12} />
                      {label}
                    </span>
                  ))
                ) : (
                  <span className="capability capability--ghost">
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

      <div className="key-chips" aria-label="Teclas em uso">
        {keys.map((key) => (
          <span className="key-chip" key={key}>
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

      <form className="inline-form" onSubmit={submit}>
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
        <span className={`pill ${full ? 'pill--warning' : 'pill--muted'}`}>
          {points.length}/{max}
        </span>
      </header>

      <div className="point-list-shell">
        {points.length ? (
          <ol className="point-list">
            {points.map(([x, y], index) => (
              <li className="point-row" key={`${x}-${y}-${index}`}>
                <span className="point-row__index">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <span className="point-row__coord">
                  x <strong>{x}</strong>
                  <span className="point-row__sep">·</span>y <strong>{y}</strong>
                </span>
                <button
                  type="button"
                  className="icon-button icon-button--danger"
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
          <div className="empty-state">
            <CrosshairIcon size={22} />
            <span>Nenhum ponto marcado ainda.</span>
          </div>
        )}
      </div>

      <button
        type="button"
        className="button button--secondary button--full"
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

      <div className={`run-status run-status--${tone}`}>
        <span className="run-status__dot" />
        <div>
          <strong>{status.text}</strong>
          <span>{selectedMode?.label}</span>
        </div>
      </div>

      <div className="controls-stack">
        {status.running ? (
          <>
            <button
              type="button"
              className="button button--primary button--full"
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
              className="button button--danger button--full"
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
            className="button button--primary button--full"
            onClick={onStart}
            disabled={busy === 'start'}
          >
            {busy === 'start' ? <Spinner /> : <PlayIcon size={17} />}
            Iniciar bot
          </button>
        )}
      </div>

      <div className="meta-grid">
        <div className="meta-item">
          <span>Teclas</span>
          <strong>{state.attack_keys.length}</strong>
        </div>
        <div className="meta-item">
          <span>Pontos</span>
          <strong>{state.capture_points.length}</strong>
        </div>
        <div className="meta-item">
          <span>Calibração</span>
          <strong>
            {calibration ? `${calibration.required_total - missing.length}/${calibration.required_total}` : '—'}
          </strong>
        </div>
      </div>

      {missing.length ? (
        <button
          type="button"
          className="calibration-alert"
          onClick={onOpenCalibration}
        >
          <span className="calibration-alert__icon">
            <SkullIcon size={18} />
          </span>
          <span className="calibration-alert__text">
            <strong>Calibração incompleta</strong>
            <span>{missing.length} exemplo(s) obrigatório(s) faltando</span>
          </span>
          <ChevronRightIcon size={17} />
        </button>
      ) : (
        <div className="calibration-ok">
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
    <div className="control-view">
      <ModeCard state={state} busy={busy} onSelectMode={onSelectMode} />
      <div className="tri-grid">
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
