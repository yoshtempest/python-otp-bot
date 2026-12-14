import { Dices, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export default function CrazyCard({ state, busy, onSetCrazyRules }) {
  const [trigger, setTrigger] = useState('')
  const [extra, setExtra] = useState('')
  const [chance, setChance] = useState('10')

  const selected = state.selected_modes ?? [state.selected_mode]
  if (!selected.includes('crazy')) return null

  const rules = state.crazy?.rules ?? []
  const max = state.crazy?.max_rules ?? 8
  const disabled = state.status.running || busy === 'crazy'
  const full = rules.length >= max

  const addRule = () => {
    const triggerValue = trigger.trim()
    const extraValue = extra.trim()
    const chanceValue = Number(chance)
    if (!triggerValue || !extraValue || !Number.isFinite(chanceValue)) return
    if (chanceValue < 0 || chanceValue > 100 || full) return
    onSetCrazyRules([
      ...rules,
      { trigger: triggerValue, extra: extraValue, chance: chanceValue },
    ])
    setTrigger('')
    setExtra('')
  }

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Dices size={17} />
          </span>
          <div>
            <h2>Crazy</h2>
            <p>Deslizes sobre a gravação escolhida</p>
          </div>
        </div>
        <span className="pill pill--muted">
          {rules.length}/{max} regra(s)
        </span>
      </header>

      <div className={styles.crazyForm}>
        <input
          value={trigger}
          onChange={(event) => setTrigger(event.target.value)}
          placeholder="tecla gatilho (w)"
          disabled={disabled}
          aria-label="Tecla gatilho"
        />
        <span className={styles.crazyArrow}>→</span>
        <input
          value={extra}
          onChange={(event) => setExtra(event.target.value)}
          placeholder="extra (z)"
          disabled={disabled}
          aria-label="Tecla extra"
        />
        <input
          type="number"
          min="0"
          max="100"
          value={chance}
          onChange={(event) => setChance(event.target.value)}
          className={styles.crazyChance}
          disabled={disabled}
          aria-label="Porcentagem de chance"
        />
        <span className={styles.crazyPercent}>%</span>
        <button
          type="button"
          className="button button--secondary"
          onClick={addRule}
          disabled={disabled || full}
        >
          {busy === 'crazy' ? <Spinner /> : <Plus size={15} />}
          Adicionar
        </button>
      </div>

      <div className={styles.crazyList}>
        {rules.length ? (
          rules.map((rule, index) => (
            <div className={styles.crazyRule} key={`${rule.trigger}-${rule.extra}-${index}`}>
              <span className={styles.crazyRuleKeys}>
                <kbd>{rule.trigger}</kbd>
                <span className={styles.crazyArrow}>→</span>
                <kbd>{rule.extra}</kbd>
              </span>
              <span className={styles.crazyRuleChance}>{rule.chance}%</span>
              <button
                type="button"
                className="icon-button"
                onClick={() => onSetCrazyRules(rules.filter((_, item) => item !== index))}
                disabled={disabled}
                title="Remover regra"
                aria-label={`Remover regra ${index + 1}`}
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))
        ) : (
          <div className={styles.emptyState}>
            <Dices size={22} />
            <span>Nenhuma regra ainda.</span>
          </div>
        )}
      </div>

      <p className="card__footnote">
        A regra lê a tecla original da gravação. No loop, cada volta inverte
        W↔S e A↔D na reprodução.
      </p>
    </section>
  )
}
