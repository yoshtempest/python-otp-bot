import { Keyboard, SlidersHorizontal } from 'lucide-react'
import { CAPABILITY_BADGES } from '../constants'
import styles from '../styles.module.css'

export default function ModeCard({ state, busy, onSelectMode }) {
  const running = state.status.running
  const selectedMode = state.modes.find(
    (mode) => mode.key === state.selected_mode,
  )

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <SlidersHorizontal size={17} />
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
                    <Keyboard size={12} />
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
