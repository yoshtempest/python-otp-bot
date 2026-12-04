import { Crosshair } from 'lucide-react'
import { Spinner } from '../../Spinner'
import { formatValue } from '../functions/formatValue'
import styles from '../styles.module.css'

const TEMPLATE_TONE = {
  ok: styles.templateStateOk,
  pending: styles.templateStatePending,
  missing: styles.templateStateMissing,
}

export function CalibrationCard({ field, cal, busyKey, disabled, onPick, onClear }) {
  const pending = field.template ? cal.pending.includes(field.template) : false
  const busy = busyKey === field.key
  let templateState = 'arquivo ausente'
  let templateTone = 'missing'
  if (pending) {
    templateState = field.template_exists
      ? 'novo recorte pendente'
      : 'recorte pendente (salve)'
    templateTone = 'pending'
  } else if (field.template_exists) {
    templateState = 'arquivo em assets'
    templateTone = 'ok'
  }

  return (
    <article className={`${styles.calCard} ${field.value ? styles.isMeasured : ''}`}>
      <div className={styles.calCardHead}>
        <div>
          <h3>{field.label}</h3>
          <span className={styles.calCardMode}>
            {field.mode === 'point' ? 'ponto' : 'região'}
            {field.use_region ? ' · usa área do BattleMenu' : ''}
          </span>
        </div>
        {field.required ? (
          <span className={`pill ${styles.pillAccent}`}>obrigatório</span>
        ) : null}
      </div>

      <div className={`${styles.calCardValue} ${field.value ? styles.hasValue : ''}`}>
        <Crosshair size={15} />
        <span>{formatValue(field)}</span>
      </div>

      {field.template ? (
        <div className={styles.templatePreview}>
          <div className={styles.templatePreviewThumb}>
            {field.asset_url ? (
              <img
                src={field.asset_url}
                alt={`Exemplo ${field.template}`}
                loading="lazy"
              />
            ) : (
              <span>sem PNG</span>
            )}
          </div>
          <div className={styles.templatePreviewMeta}>
            <code>{field.template}</code>
            <span className={`${styles.templateState} ${TEMPLATE_TONE[templateTone]}`}>
              {templateState}
            </span>
          </div>
        </div>
      ) : null}

      <div className={styles.calCardActions}>
        <button
          type="button"
          className={`button button--secondary ${styles.buttonSm}`}
          onClick={() => onPick(field)}
          disabled={disabled || busy}
          title={
            disabled
              ? 'Pare o bot antes de selecionar'
              : field.mode === 'point'
                ? 'Clique no ponto'
                : 'Arraste na tela'
          }
        >
          {busy ? <Spinner /> : <Crosshair size={15} />}
          Selecionar
        </button>
        <button
          type="button"
          className={`button ${styles.buttonGhost} ${styles.buttonSm}`}
          onClick={() => onClear(field)}
          disabled={disabled || busy || (!field.value && !pending)}
        >
          Limpar
        </button>
      </div>
    </article>
  )
}