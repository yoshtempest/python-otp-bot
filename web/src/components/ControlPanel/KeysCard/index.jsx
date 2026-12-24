import { useState } from 'react'
import { Check, Keyboard, Plus, Trash2 } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

function LoopIntervalForm({ interval, running, busy, onSave }) {
  const [draft, setDraft] = useState(String(interval.seconds))
  const disabled = running || busy === 'interval'
  const changed = draft !== '' && Number(draft) !== interval.seconds

  const submit = (event) => {
    event.preventDefault()
    if (changed) onSave(Number(draft))
  }

  return (
    <>
      <label className={styles.intervalLabel} htmlFor="loop-interval">
        Tempo entre loops (segundos)
      </label>
      <form className={styles.inlineForm} onSubmit={submit}>
        <input
          id="loop-interval"
          type="number"
          min={interval.min}
          max={interval.max}
          step="any"
          required
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          disabled={disabled}
        />
        <button
          type="submit"
          className="button button--secondary"
          disabled={disabled || !changed}
        >
          {busy === 'interval' ? <Spinner /> : <Check size={16} />}
          Salvar
        </button>
      </form>
      <p className="card__footnote">
        Em uso: {interval.seconds}s. Entre uma tecla e outra, a pausa é sorteada de 1 a 2s.
      </p>
    </>
  )
}

export default function KeysCard({ state, busy, onAddKeys, onRemoveKey, onSetLoopInterval }) {
  const [draft, setDraft] = useState('')
  const running = state.status.running
  const keys = state.attack_keys
  const keyboardOnly = (state.selected_modes ?? [state.selected_mode]).includes('keyboard_only')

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
            <Keyboard size={17} />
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
              <Trash2 size={13} />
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
          {busy === 'keys' ? <Spinner /> : <Plus size={16} />}
          Adicionar
        </button>
      </form>

      <p className="card__footnote">
        Separe por espaço, vírgula ou +. Nomes como <code>space</code>,{' '}
        <code>enter</code> e <code>f1</code> também funcionam.
      </p>

      {keyboardOnly && (
        <LoopIntervalForm
          interval={state.loop_interval}
          running={running}
          busy={busy}
          onSave={onSetLoopInterval}
        />
      )}
    </section>
  )
}
