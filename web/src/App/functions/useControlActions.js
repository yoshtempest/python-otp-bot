import { useCallback } from 'react'
import { api } from '../../api'
import { wait } from './wait'

export function useControlActions({ state, run, showToast, refresh, setHint }) {
  const selectMode = useCallback((mode) => {
    if (!state || state.status.running) return
    run('mode', () => api.setMode(mode))
  }, [run, state])

  const addKeys = useCallback(async (text) => {
    if (!state) return null
    return run('keys', () => api.setAttackKeys([...state.attack_keys, text]))
  }, [run, state])

  const removeKey = useCallback((key) => {
    if (!state || state.attack_keys.length <= 1) return
    run('keys', () => api.setAttackKeys(state.attack_keys.filter((item) => item !== key)), null)
  }, [run, state])

  const setMimic = useCallback((action, recording, loop) => {
    if (!state || state.status.running) return
    run('mimic', () => api.setMimic(action, recording, loop))
  }, [run, state])

  const deleteMimicRecording = useCallback((name) => {
    if (!state || state.status.running || !name) return
    run('mimic', () => api.deleteMimicRecording(name))
  }, [run, state])

  const pickPoint = useCallback(async () => {
    setHint('Clique no local desejado na tela. O navegador será minimizado e volta logo após o clique.')
    await wait(900)
    try {
      return await run('point', api.pickPoint, 'Ponto adicionado.')
    } finally {
      setHint(null)
    }
  }, [run, setHint])

  const removePoint = useCallback((index) => {
    run('point', () => api.removePoint(index))
  }, [run])

  const start = useCallback(async () => {
    const result = await run('start', api.start)
    if (result) showToast('Bot iniciado. Use Ativar ou pressione F6 para ligar.', 'success')
  }, [run, showToast])

  const stop = useCallback(async () => {
    const result = await run('stop', api.stop)
    if (result) {
      showToast('Encerrando a thread do bot…', 'info')
      window.setTimeout(refresh, 900)
    }
  }, [run, refresh, showToast])

  const toggle = useCallback(async () => {
    const result = await run('toggle', api.toggle)
    if (result) showToast(result.status.active ? 'Bot ativado.' : 'Bot pausado.', 'success')
  }, [run, showToast])

  return { selectMode, addKeys, removeKey, setMimic, deleteMimicRecording, pickPoint, removePoint, start, stop, toggle }
}
