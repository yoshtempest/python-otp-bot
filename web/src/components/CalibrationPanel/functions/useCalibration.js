import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../../api'
import { clampInt } from './clampInit'
import { wait } from './wait'

export function useCalibration({ running, onRefreshState, showToast, setHint }) {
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

  useEffect(() => { load() }, [load])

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
        // A prévia é secundária.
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
      if (result.cancelled) showToast('Seleção cancelada.', 'info')
      else showToast(`"${field.label}" atualizado. Clique em Salvar tudo para aplicar.`, 'success')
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
      if (summary.missing.length) parts.push(`faltam ${summary.missing.length} exemplo(s)`)
      showToast(`Calibração salva em ${cal.file}. ${parts.join(' · ')}`, summary.missing.length ? 'info' : 'success')
      onRefreshState()
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return { cal, cols, setCols, rows, setRows, options, setOptions, preview, loading, error, busyKey, saving, load, pick, clear, save }
}
