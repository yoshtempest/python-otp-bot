import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../api'
import {
  AlertIcon,
  CheckIcon,
  ChevronRightIcon,
  CrosshairIcon,
  RefreshIcon,
  SlidersIcon,
} from '../../icons'
import styles from './styles.module.css'

const wait = (milliseconds) =>
  new Promise((resolve) => setTimeout(resolve, milliseconds))

const TEMPLATE_TONE = {
  ok: styles.templateStateOk,
  pending: styles.templateStatePending,
  missing: styles.templateStateMissing,
}

function clampInt(value, min, max, fallback) {
  const parsed = Number.parseInt(value, 10)
  if (Number.isNaN(parsed)) return fallback
  return Math.min(max, Math.max(min, parsed))
}

function formatValue(field) {
  if (!Array.isArray(field.value)) return 'não medido'
  const [x, y, width, height] = field.value
  if (field.mode === 'point') {
    return `x ${x} · y ${y}`
  }
  return `${width} × ${height} px · em (${x}, ${y})`
}

function Spinner() {
  return <span className="button-spinner" aria-hidden="true" />
}

function CalibrationCard({ field, cal, busyKey, disabled, onPick, onClear }) {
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
        <CrosshairIcon size={15} />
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
          title={disabled ? 'Pare o bot antes de selecionar' : 'Arrastar na tela'}
        >
          {busy ? <Spinner /> : <CrosshairIcon size={15} />}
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

export default function CalibrationPanel({
  running,
  onRefreshState,
  showToast,
  setHint,
}) {
  const [cal, setCal] = useState(null)
  const [cols, setCols] = useState(5)
  const [rows, setRows] = useState(4)
  const [options, setOptions] = useState({})
  const [preview, setPreview] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [busyKey, setBusyKey] = useState(null)
  const [saving, setSaving] = useState(false)
  const loadedOnce = useRef(false)

  const applySnapshot = useCallback((snapshot, syncFields = true) => {
    setCal(snapshot)
    if (syncFields) {
      setCols(snapshot.cols)
      setRows(snapshot.rows)
      setOptions(snapshot.options)
      setPreview(snapshot.preview)
    }
  }, [])

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const snapshot = await api.calibration()
      applySnapshot(snapshot)
      setError(null)
      loadedOnce.current = true
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [applySnapshot])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    if (!cal) return undefined
    const timer = window.setTimeout(async () => {
      try {
        const result = await api.preview({
          cols: clampInt(cols, 1, 50, 5),
          rows: clampInt(rows, 1, 50, 4),
          options,
        })
        setPreview(result.preview)
      } catch {
        // A prévia é secundária: mantém a última lista válida.
      }
    }, 300)
    return () => window.clearTimeout(timer)
  }, [cal, cols, rows, options])

  const pick = async (field) => {
    if (running) {
      showToast('Pare o bot antes de recalibrar.', 'error')
      return
    }
    setBusyKey(field.key)
    setHint(
      'Arraste sobre o elemento no jogo. O navegador será minimizado e volta assim que você soltar o mouse.',
    )
    await wait(900)
    try {
      const result = await api.pickRegion(field.key)
      setCal(result.calibration)
      if (result.cancelled) {
        showToast('Seleção cancelada.', 'info')
      } else {
        showToast(
          `"${field.label}" atualizado. Clique em Salvar tudo para aplicar.`,
          'success',
        )
      }
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setBusyKey(null)
      setHint(null)
    }
  }

  const clear = async (field) => {
    setBusyKey(field.key)
    try {
      const result = await api.clearRegion(field.key)
      setCal(result.calibration)
      showToast(`"${field.label}" limpo.`, 'info')
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setBusyKey(null)
    }
  }

  const save = async () => {
    if (!cal) return
    if (cal.missing.length) {
      const confirmed = window.confirm(
        `Faltam exemplos obrigatórios: ${cal.missing.join(', ')}.\n\nSalvar mesmo assim?`,
      )
      if (!confirmed) return
    }
    setSaving(true)
    try {
      const result = await api.saveCalibration({
        cols: clampInt(cols, 1, 50, 5),
        rows: clampInt(rows, 1, 50, 4),
        options,
      })
      applySnapshot(result.calibration)
      const summary = result.summary
      const parts = [
        `${summary.written.length} imagem(ns) gravada(s)`,
        `BattleMenu ${summary.battle_images}/2`,
        `locais ${summary.click_points}/3`,
      ]
      if (summary.missing.length) {
        parts.push(`faltam ${summary.missing.length} exemplo(s)`)
      }
      showToast(
        `Calibração salva em ${cal.file}. ${parts.join(' · ')}`,
        summary.missing.length ? 'info' : 'success',
      )
      onRefreshState()
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  if (loading && !cal) {
    return (
      <div className={styles.calibrationLoading}>
        <span className="button-spinner" />
        Carregando calibração…
      </div>
    )
  }

  if (!cal) {
    return (
      <div className={styles.errorBanner}>
        <AlertIcon size={18} />
        <div>
          <strong>Não foi possível carregar a calibração.</strong>
          <span>{error}</span>
        </div>
        <button type="button" className="button button--secondary" onClick={load}>
          <RefreshIcon size={16} />
          Tentar de novo
        </button>
      </div>
    )
  }

  return (
    <div className={styles.calibrationView}>
      <section className={`card ${styles.calibrationIntro}`}>
        <div className={styles.calibrationIntroText}>
          <h2>Calibração visual</h2>
          <p>
            Abra o jogo com o painel de loot visível e o BattleMenu na tela.
            Clique em <strong>Selecionar</strong> e arraste sobre cada elemento.
            O navegador minimiza sozinho para o recorte não capturar a interface.
          </p>
          <div className={styles.calibrationSteps}>
            <span><b>1</b> Marque a borda do painel, o X e uma célula vazia.</span>
            <span><b>2</b> Marque a área do BattleMenu e capture com/sem inimigo.</span>
            <span><b>3</b> Ajuste a grade e clique em Salvar tudo.</span>
          </div>
        </div>
        <div className={styles.calibrationIntroSide}>
          <span className="pill pill--muted">{cal.fields.length} campos</span>
          <span className="pill pill--muted">{cal.file}</span>
          <button
            type="button"
            className={`button ${styles.buttonGhost} ${styles.buttonSm}`}
            onClick={load}
            disabled={loading || saving || busyKey !== null}
          >
            {loading ? <span className="button-spinner" /> : <RefreshIcon size={15} />}
            Recarregar
          </button>
        </div>
      </section>

      {running ? (
        <div className={`${styles.notice} ${styles.noticeWarning}`}>
          <AlertIcon size={17} />
          O bot está em execução. As alterações salvas valem para a próxima
          execução; seleções na tela ficam bloqueadas até parar.
        </div>
      ) : null}

      {error ? (
        <div className={`${styles.notice} ${styles.noticeError}`}>
          <AlertIcon size={17} />
          {error}
        </div>
      ) : null}

      <div className={styles.calGrid}>
        {cal.fields.map((field) => (
          <CalibrationCard
            key={field.key}
            field={field}
            cal={cal}
            busyKey={busyKey}
            disabled={running || saving}
            onPick={pick}
            onClear={clear}
          />
        ))}
      </div>

      <div className={styles.calBottomGrid}>
        <section className="card">
          <header className="card__header">
            <div className="card__title">
              <span className="icon-chip">
                <SlidersIcon size={17} />
              </span>
              <div>
                <h2>Grade e opções</h2>
                <p>Aplicadas ao config.py ao salvar</p>
              </div>
            </div>
          </header>

          <div className={styles.optionGrid}>
            <label className={styles.field}>
              <span>Colunas</span>
              <input
                type="number"
                min="1"
                max="50"
                value={cols}
                onChange={(event) => setCols(event.target.value)}
              />
            </label>
            <label className={styles.field}>
              <span>Linhas</span>
              <input
                type="number"
                min="1"
                max="50"
                value={rows}
                onChange={(event) => setRows(event.target.value)}
              />
            </label>
          </div>

          <div className={styles.checkboxList}>
            {cal.bool_keys.map((key) => (
              <label className={styles.checkbox} key={key}>
                <input
                  type="checkbox"
                  checked={Boolean(options[key])}
                  onChange={(event) =>
                    setOptions((current) => ({
                      ...current,
                      [key]: event.target.checked,
                    }))
                  }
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
              <span className="icon-chip">
                <ChevronRightIcon size={17} />
              </span>
              <div>
                <h2>Valores que serão usados</h2>
                <p>Prévia calculada pela API Python</p>
              </div>
            </div>
          </header>
          <pre className={styles.previewList}>
            {preview.length ? preview.join('\n') : 'Nada calibrado ainda.'}
          </pre>
          <p className="card__footnote">
            Arquivo: <code>{cal.file_path}</code> · Exemplos:{' '}
            <code>{cal.assets_dir}</code>
          </p>
        </section>
      </div>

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
        <button
          type="button"
          className="button button--primary"
          onClick={save}
          disabled={saving || busyKey !== null}
        >
          {saving ? <Spinner /> : <CheckIcon size={17} />}
          Salvar tudo
        </button>
      </div>
    </div>
  )
}
