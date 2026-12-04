import { Check } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export function SaveBar({ cal, saving, busyKey, onSave }) {
  return (
    <div className={styles.saveBar}>
      <div className={styles.saveBarInfo}>
        <strong>
          {cal.missing.length
            ? `Faltam ${cal.missing.length} exemplo(s) obrigatório(s)`
            : 'Calibração obrigatória completa'}
        </strong>
        <span>
          {cal.pending.length
            ? `${cal.pending.length} recorte(s) novo(s) aguardando salvar`
            : `Salvo em ${cal.file}`}
        </span>
      </div>
      <button type="button" className="button button--primary" onClick={onSave} disabled={saving || busyKey !== null}>
        {saving ? <Spinner /> : <Check size={17} />}
        Salvar tudo
      </button>
    </div>
  )
}
