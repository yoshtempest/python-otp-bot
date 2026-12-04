import { RefreshCw, TriangleAlert } from 'lucide-react'
import { CalibrationCard } from './Card'
import { CalibrationIntro } from './Intro'
import { CalibrationOptions } from './Options'
import { SaveBar } from './SaveBar'
import { useCalibration } from './functions/useCalibration'
import styles from './styles.module.css'

export default function CalibrationPanel({ running, onRefreshState, showToast, setHint }) {
  const cal = useCalibration({ running, onRefreshState, showToast, setHint })

  if (cal.loading && !cal.cal) {
    return (
      <div className={styles.calibrationLoading}>
        <span className="button-spinner" />
        Carregando calibração…
      </div>
    )
  }

  if (!cal.cal) {
    return (
      <div className={styles.errorBanner}>
        <TriangleAlert size={18} />
        <div>
          <strong>Não foi possível carregar a calibração.</strong>
          <span>{cal.error}</span>
        </div>
        <button type="button" className="button button--secondary" onClick={cal.load}>
          <RefreshCw size={16} />
          Tentar de novo
        </button>
      </div>
    )
  }

  return (
    <div className={styles.calibrationView}>
      <CalibrationIntro
        cal={cal.cal}
        loading={cal.loading}
        saving={cal.saving}
        busyKey={cal.busyKey}
        running={running}
        error={cal.error}
        onLoad={cal.load}
      />

      <div className={styles.calGrid}>
        {cal.cal.fields.map((field) => (
          <CalibrationCard
            key={field.key}
            field={field}
            cal={cal.cal}
            busyKey={cal.busyKey}
            disabled={running || cal.saving}
            onPick={cal.pick}
            onClear={cal.clear}
          />
        ))}
      </div>

      <CalibrationOptions
        cal={cal.cal}
        cols={cal.cols}
        setCols={cal.setCols}
        rows={cal.rows}
        setRows={cal.setRows}
        options={cal.options}
        setOptions={cal.setOptions}
        preview={cal.preview}
      />

      <SaveBar cal={cal.cal} saving={cal.saving} busyKey={cal.busyKey} onSave={cal.save} />
    </div>
  )
}
