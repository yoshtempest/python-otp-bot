import { ImagePlus, ScanEye, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Spinner } from '../../Spinner'
import shared from '../styles.module.css'
import styles from './styles.module.css'

export default function ReactionsCard({ state, busy, onPick, onRemove }) {
  const [message, setMessage] = useState('')
  const [keys, setKeys] = useState('w a s d')
  const [repeat, setRepeat] = useState(false)

  const selected = state.selected_modes ?? [state.selected_mode]
  if (!selected.includes('mimic')) return null

  const reactions = state.mimic?.reactions ?? []
  const max = state.mimic?.max_reactions ?? 5
  const disabled = state.status.running || busy === 'reaction'
  const full = reactions.length >= max

  const add = async (event) => {
    event.preventDefault()
    if (disabled || full || !message.trim() || !keys.trim()) return
    const result = await onPick({
      message: message.trim(),
      keys: [keys],
      behavior: repeat ? 'while_visible' : 'once',
    })
    if (result) setMessage('')
  }

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <ScanEye size={17} />
          </span>
          <div>
            <h2>Reações do Mímico</h2>
            <p>Muda a abordagem quando uma imagem aparece na tela</p>
          </div>
        </div>
        <span className="pill pill--muted">
          {reactions.length}/{max} reação(ões)
        </span>
      </header>

      <form className={styles.form} onSubmit={add}>
        <input
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Mensagem (ex.: inimigo apareceu)"
          maxLength={120}
          disabled={disabled}
          aria-label="Mensagem da reação"
        />
        <input
          value={keys}
          onChange={(event) => setKeys(event.target.value)}
          placeholder="Teclas (w a s d)"
          disabled={disabled}
          aria-label="Teclas da reação"
        />
        <button
          type="submit"
          className="button button--secondary"
          disabled={disabled || full || !message.trim() || !keys.trim()}
        >
          {busy === 'reaction' ? <Spinner /> : <ImagePlus size={15} />}
          Selecionar imagem
        </button>
      </form>

      <label className={shared.mimicLoop}>
        <input
          type="checkbox"
          checked={repeat}
          onChange={(event) => setRepeat(event.target.checked)}
          disabled={disabled}
        />
        Repetir as teclas até a imagem sumir
      </label>

      <div className={shared.crazyList}>
        {reactions.length ? (
          reactions.map((reaction, index) => (
            <div className={shared.crazyRule} key={reaction.image}>
              <span className={styles.message}>{reaction.message}</span>
              <span className={styles.keys}>
                {reaction.keys.map((key) => (
                  <kbd key={key}>{key}</kbd>
                ))}
              </span>
              <span className={styles.behavior}>
                {reaction.behavior === 'while_visible' ? 'até sumir' : '1x cada'}
              </span>
              <button
                type="button"
                className="icon-button"
                onClick={() => onRemove(index)}
                disabled={disabled}
                title="Remover reação"
                aria-label={`Remover reação ${reaction.message}`}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))
        ) : (
          <div className={shared.emptyState}>
            <ScanEye size={22} />
            <span>Nenhuma reação ainda.</span>
          </div>
        )}
      </div>

      <p className="card__footnote">
        Ao detectar a imagem, a gravação espera, as teclas saem em ordem aleatória
        com 0,1 a 1s entre elas e a reprodução continua de onde parou.
      </p>
    </section>
  )
}
