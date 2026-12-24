/** Chamadas à API em Python (mesma origem ou proxy do Vite). */

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(options.headers ?? {}),
    },
  })

  const raw = await response.text()
  let data = null
  if (raw) {
    try {
      data = JSON.parse(raw)
    } catch {
      data = { detail: raw }
    }
  }

  if (!response.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : detail
          ? JSON.stringify(detail)
          : `Erro ${response.status}`
    throw new Error(message)
  }

  return data
}

const json = (method, body) => ({
  method,
  body: JSON.stringify(body),
})

export const api = {
  state: () => request('/api/state'),
  profile: () => request('/api/profile'),
  setNickname: (nickname) =>
    request('/api/profile/nickname', json('PUT', { nickname })),
  setAvatar: (image) =>
    request('/api/profile/avatar', json('PUT', { image })),
  music: () => request('/api/music'),
  pickMusic: () => request('/api/music/pick', { method: 'POST' }),
  clearMusic: () => request('/api/music', { method: 'DELETE' }),
  setMode: (mode) => request('/api/mode', json('PUT', { mode })),
  setModes: (modes) => request('/api/modes', json('PUT', { modes })),
  setAttackKeys: (keys) => request('/api/attack-keys', json('PUT', { keys })),
  setLoopInterval: (seconds) =>
    request('/api/loop-interval', json('PUT', { seconds })),
  setMimic: (action, recording, loop) =>
    request('/api/mimic', json('PUT', { action, recording, loop })),
  deleteMimicRecording: (name) =>
    request(`/api/mimic/recordings/${encodeURIComponent(name)}`, { method: 'DELETE' }),
  pickMimicReaction: (reaction) =>
    request('/api/mimic/reactions/pick', json('POST', reaction)),
  removeMimicReaction: (index) =>
    request(`/api/mimic/reactions/${index}`, { method: 'DELETE' }),
  setCrazyRules: (rules) => request('/api/crazy', json('PUT', { rules })),
  pickPoint: () => request('/api/capture-points/pick', { method: 'POST' }),
  removePoint: (index) =>
    request(`/api/capture-points/${index}`, { method: 'DELETE' }),
  start: () => request('/api/bot/start', { method: 'POST' }),
  stop: () => request('/api/bot/stop', { method: 'POST' }),
  toggle: () => request('/api/bot/toggle', { method: 'POST' }),
  calibration: () => request('/api/calibration'),
  preview: (body) => request('/api/calibration/preview', json('POST', body)),
  pickRegion: (key) => request('/api/calibration/pick', json('POST', { key })),
  clearRegion: (key) =>
    request('/api/calibration/clear', json('POST', { key })),
  saveCalibration: (body) =>
    request('/api/calibration/save', json('POST', body)),
  bobbyDataset: () => request('/api/bobby/dataset'),
  bobbyCapture: () => request('/api/bobby/dataset/capture', { method: 'POST' }),
  bobbyMutations: () => request('/api/bobby/dataset/mutations', { method: 'POST' }),
  bobbyModel: () => request('/api/bobby/model'),
  bobbyTrain: () => request('/api/bobby/train', { method: 'POST' }),
}
