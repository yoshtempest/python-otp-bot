import { useState } from 'react'
import { Keyboard, Plus, Trash2 } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export default function KeysCard({ state, busy, onAddKeys, onRemoveKey }) {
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
    </section>
  )
}
