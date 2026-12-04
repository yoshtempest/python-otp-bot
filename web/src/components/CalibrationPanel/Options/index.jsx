import { ChevronRight, SlidersHorizontal } from 'lucide-react'
import styles from '../styles.module.css'

export function CalibrationOptions({ cal, cols, setCols, rows, setRows, options, setOptions, preview }) {
  return (
    <div className={styles.calBottomGrid}>
      <section className="card">
        <header className="card__header">
          <div className="card__title">
            <span className="icon-chip"><SlidersHorizontal size={17} /></span>
            <div>
              <h2>Grade e opções</h2>
              <p>Aplicadas ao config.py ao salvar</p>
            </div>
          </div>
        </header>
        <div className={styles.optionGrid}>
          <label className={styles.field}>
            <span>Colunas</span>
            <input type="number" min="1" max="50" value={cols} onChange={(e) => setCols(e.target.value)} />
          </label>
          <label className={styles.field}>
            <span>Linhas</span>
            <input type="number" min="1" max="50" value={rows} onChange={(e) => setRows(e.target.value)} />
          </label>
        </div>
        <div className={styles.checkboxList}>
          {cal.bool_keys.map((key) => (
            <label className={styles.checkbox} key={key}>
              <input
                type="checkbox"
                checked={Boolean(options[key])}
                onChange={(event) => setOptions((current) => ({ ...current, [key]: event.target.checked }))}
              />
              <span className={styles.checkboxBox} aria-hidden="true" />
              <span>{cal.option_labels[key] ?? key}</span>
            </label>
          ))}
        </div>
      </section>

      <section className={`card ${styles.previewCard}`}>
        <header className="card__header">
          <div className="card__title">
            <span className="icon-chip"><ChevronRight size={17} /></span>
            <div>
              <h2>Valores que serão usados</h2>
              <p>Prévia calculada pela API Python</p>
            </div>
          </div>
        </header>
        <pre className={styles.previewList}>{preview.length ? preview.join('\n') : 'Nada calibrado ainda.'}</pre>
        <p className="card__footnote">
          Arquivo: <code>{cal.file_path}</code> · Exemplos: <code>{cal.assets_dir}</code>
        </p>
      </section>
    </div>
  )
}
