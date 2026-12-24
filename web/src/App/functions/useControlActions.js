import { useCallback } from 'react'
import { api } from '../../api'
import { wait } from './wait'

export function useControlActions({ state, run, showToast, refresh, setHint }) {
  const toggleMode = useCallback((mode) => {
    if (!state || state.status.running) return
    const current = state.selected_modes ?? [state.selected_mode]
    const next = current.includes(mode)
      ? current.filter((item) => item !== mode)
      : [...current, mode]
    if (!next.length) {
      showToast('Mantenha pelo menos um modo selecionado.', 'info')
      return
    }
    run('mode', () => api.setModes(next))
  }, [run, showToast, state])

  const addKeys = useCallback(async (text) => {
    if (!state) return null
    return run('keys', () => api.setAttackKeys([...state.attack_keys, text]))
  }, [run, state])

  const removeKey = useCallback((key) => {
    if (!state || state.attack_keys.length <= 1) return
    run('keys', () => api.setAttackKeys(state.attack_keys.filter((item) => item !== key)), null)
  }, [run, state])

  const setLoopInterval = useCallback((seconds) => {
    if (!state || state.status.running) return
    run('interval', () => api.setLoopInterval(seconds), 'Tempo entre loops atualizado.')
  }, [run, state])

  const setMimic = useCallback((action, recording, loop) => {
    if (!state || state.status.running) return
    run('mimic', () => api.setMimic(action, recording, loop))
  }, [run, state])

  const deleteMimicRecording = useCallback((name) => {
    if (!state || state.status.running || !name) return
    run('mimic', () => api.deleteMimicRecording(name))
  }, [run, state])

  const pickMimicReaction = useCallback(async (reaction) => {
    if (!state || state.status.running) return null
    setHint('Arraste sobre a imagem que o bot deve reconhecer. O navegador será minimizado; ESC cancela.')
    await wait(900)
    try {
      return await run('reaction', () => api.pickMimicReaction(reaction), 'Reação adicionada.')
    } finally {
      setHint(null)
    }
  }, [run, setHint, state])

  const removeMimicReaction = useCallback((index) => {
    if (!state || state.status.running) return
    run('reaction', () => api.removeMimicReaction(index))
  }, [run, state])

  const setCrazyRules = useCallback((rules) => {
    if (!state || state.status.running) return
    run('crazy', () => api.setCrazyRules(rules))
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

  const updateNickname = useCallback(
    (nickname) => run('profile', () => api.setNickname(nickname), 'Apelido atualizado.'),
    [run],
  )

  const updateAvatar = useCallback(
    (image) => run('avatar', () => api.setAvatar(image), 'Foto de perfil atualizada.'),
    [run],
  )

  const pickMusic = useCallback(async () => {
    const result = await run('music', api.pickMusic)
    if (!result) return
    if (result.cancelled) {
      showToast('Nenhuma música selecionada.', 'info')
      return
    }
    if (result.music?.name) {
      showToast(`Música de fundo definida: ${result.music.name}`, 'success')
    }
  }, [run, showToast])

  const clearMusic = useCallback(() => {
    run('music', api.clearMusic, 'Música de fundo removida.')
  }, [run])

  return { toggleMode, addKeys, removeKey, setLoopInterval, setMimic, deleteMimicRecording, pickMimicReaction, removeMimicReaction, setCrazyRules, pickPoint, removePoint, start, stop, toggle, updateNickname, updateAvatar, pickMusic, clearMusic }
}
