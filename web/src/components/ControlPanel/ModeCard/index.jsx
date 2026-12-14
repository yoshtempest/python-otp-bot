import { Keyboard, SlidersHorizontal } from 'lucide-react'
import { CAPABILITY_BADGES } from '../constants'
import styles from '../styles.module.css'

export default function ModeCard({ state, busy, onToggleMode }) {
  const running = state.status.running
  const selectedModes = state.selected_modes ?? [state.selected_mode]
  const selectedSet = new Set(selectedModes)
  const selectedLabels = state.modes
    .filter((mode) => selectedSet.has(mode.key))
    .map((mode) => mode.label)

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <SlidersHorizontal size={17} />
          </span>
          <div>
            <h2>Modos de operação</h2>
            <p>
              {selectedLabels.length
                ? `Selecionados: ${selectedLabels.join(' + ')}`
                : 'Escolha um ou mais modos'}
            </p>
          </div>
        </div>
        <span className="pill pill--muted">
          {selectedModes.length} de {state.modes.length}
        </span>
      </header>

      <div className={styles.modeGrid}>
        {state.modes.map((mode) => {
          const selected = selectedSet.has(mode.key)
          const activeBadges = CAPABILITY_BADGES.filter(
            (badge) => mode.capabilities?.[badge.key],
          )
          return (
            <button
              type="button"
              key={mode.key}
              className={`${styles.modeOption} ${selected ? styles.isSelected : ''}`}
              onClick={() => onToggleMode(mode.key)}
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
                    <Keyboard size={12} />
                    somente teclas
                  </span>
                )}
              </span>
            </button>
          )
        })}
      </div>
      <p className="card__footnote">
        Clique para marcar ou desmarcar. Modos que compartilham funções não
        podem rodar juntos.
        {running ? ' Pare o bot para trocar os modos.' : ''}
      </p>
    </section>
  )
}
