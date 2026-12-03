import { Crosshair, Plus, Trash2 } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export default function PointsCard({ state, busy, onPickPoint, onRemovePoint }) {
  const running = state.status.running
  const points = state.capture_points
  const max = state.capture_points_max
  const full = points.length >= max

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Crosshair size={17} />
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
                  <Trash2 size={15} />
                </button>
              </li>
            ))}
          </ol>
        ) : (
          <div className={styles.emptyState}>
            <Crosshair size={22} />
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
        {busy === 'point' ? <Spinner /> : <Plus size={16} />}
        {full ? 'Limite atingido' : 'Adicionar ponto na tela'}
      </button>

      <p className="card__footnote">
        O navegador é minimizado e o próximo clique esquerdo vira um ponto.
      </p>
    </section>
  )
}
