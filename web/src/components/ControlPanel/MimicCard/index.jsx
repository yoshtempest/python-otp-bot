import { CircleDot, RefreshCw, Repeat, Trash2 } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

const ACTIONS = [
  { key: 'record', label: 'Gravar' },
  { key: 'play', label: 'Reproduzir' },
]

export default function MimicCard({ state, busy, onSetMimic, onDeleteRecording, onRefresh }) {
  const selectedKeys = state.selected_modes ?? [state.selected_mode]
  const isMimic = selectedKeys.includes('mimic')
  const isMegazord = selectedKeys.includes('megazord')
  const isCrazy = selectedKeys.includes('crazy')
  if (!isMimic && !isMegazord && !isCrazy) return null

  const mimic = state.mimic ?? { action: 'record', recordings: [] }
  const recordings = mimic.recordings ?? []
  const running = state.status.running
  const disabled = running || busy === 'mimic'

  const chooseAction = (action) => {
    if (disabled) return
    if (action === 'play' && !mimic.recording && !recordings.length) return
    onSetMimic(action, mimic.recording ?? recordings[0] ?? null, mimic.loop)
  }

  const chooseRecording = (event) => {
    onSetMimic(mimic.action, event.target.value || null, mimic.loop)
  }

  const toggleLoop = (event) => {
    onSetMimic(mimic.action, mimic.recording ?? recordings[0] ?? null, event.target.checked)
  }

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Repeat size={17} />
          </span>
          <div>
            <h2>{isMegazord ? 'Megazord' : isCrazy ? 'Crazy' : 'Mímico'}</h2>
            <p>
              {isMegazord
                ? 'Reproduz a gravação com O mais honrado e rajadas do Gatuno'
                : isCrazy
                  ? 'Reproduz a gravação com deslizes e inversão no loop'
                  : 'Grave ou reproduza seus movimentos de mouse e teclado'}
            </p>
          </div>
        </div>
        <span className="pill pill--muted">{recordings.length} gravação(ões)</span>
      </header>

      {isMegazord || isCrazy ? (
        <p className={styles.mimicNote}>
          {isMegazord
            ? 'O Megazord sempre reproduz a gravação selecionada.'
            : 'O Crazy sempre reproduz a gravação selecionada.'}
        </p>
      ) : (
        <div className={styles.mimicActions}>
          {ACTIONS.map(({ key, label }) => (
            <button
              type="button"
              key={key}
              className={`button button--secondary ${styles.mimicAction} ${mimic.action === key ? styles.mimicActionSelected : ''}`}
              onClick={() => chooseAction(key)}
              disabled={disabled}
              aria-pressed={mimic.action === key}
            >
              <CircleDot size={15} />
              {label}
            </button>
          ))}
        </div>
      )}

      <div className={styles.mimicRow}>
        <select
          className={styles.mimicSelect}
          value={mimic.recording ?? ''}
          onChange={chooseRecording}
          disabled={disabled || !recordings.length}
          aria-label="Gravação do mímico"
        >
          {recordings.length ? (
            recordings.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))
          ) : (
            <option value="">Nenhuma gravação ainda</option>
          )}
        </select>
        <button
          type="button"
          className="icon-button"
          onClick={() => {
            if (!mimic.recording) return
            if (window.confirm(`Excluir a gravação ${mimic.recording}?`)) {
              onDeleteRecording(mimic.recording)
            }
          }}
          disabled={disabled || !mimic.recording}
          title="Excluir gravação"
          aria-label="Excluir gravação"
        >
          <Trash2 size={15} />
        </button>
        <button
          type="button"
          className="icon-button"
          onClick={onRefresh}
          disabled={running || busy === 'mimic'}
          title="Atualizar lista de gravações"
          aria-label="Atualizar lista de gravações"
        >
          {busy === 'mimic' ? <Spinner /> : <RefreshCw size={15} />}
        </button>
      </div>

      <label className={styles.mimicLoop}>
        <input
          type="checkbox"
          checked={Boolean(mimic.loop)}
          onChange={toggleLoop}
          disabled={disabled}
        />
        Repetir em loop até F6 parar
      </label>

      <p className="card__footnote">
        {isMegazord
          ? 'O Gatuno roda por 10s sempre que a gravação ficar 5s sem W/A/S/D.'
          : isCrazy
            ? 'Loop alterna W↔S e A↔D a cada volta; regras de deslize ficam no cartão Crazy.'
            : 'F6 inicia e pausa. Ao gravar, os eventos são salvos quando você pausa.'}{' '}
        Deixe o jogo em primeiro plano antes de gravar.
        {mimic.recordings_dir ? ` Pasta: ${mimic.recordings_dir}` : ''}
      </p>
    </section>
  )
}
