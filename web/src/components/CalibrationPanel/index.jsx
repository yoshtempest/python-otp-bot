import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Check,
  ChevronRight,
  RefreshCw,
  SlidersHorizontal,
  TriangleAlert,
} from 'lucide-react'
import { api } from '../../api'
import { Spinner } from '../Spinner'
import { CalibrationCard } from './Card'
import { clampInt } from './functions/clampInit'
import { wait } from './functions/wait'
import styles from './styles.module.css'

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
      field.mode === 'point'
        ? 'Clique no ponto no jogo. O navegador será minimizado e volta assim que você clicar.'
        : 'Arraste sobre o elemento no jogo. O navegador será minimizado e volta assim que você soltar o mouse.',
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
        <TriangleAlert size={18} />
        <div>
          <strong>Não foi possível carregar a calibração.</strong>
          <span>{error}</span>
        </div>
        <button type="button" className="button button--secondary" onClick={load}>
          <RefreshCw size={16} />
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
            <span><b>4</b> Para o BobbyFischer, marque as 3 imagens superiores, as 3 inferiores, a área do desafio e o botão confirmar.</span>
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
            {loading ? <span className="button-spinner" /> : <RefreshCw size={15} />}
            Recarregar
          </button>
        </div>
      </section>

      {running ? (
        <div className={`${styles.notice} ${styles.noticeWarning}`}>
          <TriangleAlert size={17} />
          O bot está em execução. As alterações salvas valem para a próxima
          execução; seleções na tela ficam bloqueadas até parar.
        </div>
      ) : null}

      {error ? (
        <div className={`${styles.notice} ${styles.noticeError}`}>
          <TriangleAlert size={17} />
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
                <SlidersHorizontal size={17} />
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
                <ChevronRight size={17} />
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
          {saving ? <Spinner /> : <Check size={17} />}
          Salvar tudo
        </button>
      </div>
    </div>
  )
}
