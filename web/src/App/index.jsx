import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api'
import CalibrationPanel from '../components/CalibrationPanel'
import ControlPanel from '../components/ControlPanel'
import { HintOverlay, Toast } from '../components/Overlays'
import { MAX_LOG_CHARS } from './constants'
import BootScreen from './BootScreen'
import Footer from './Footer'
import Topbar from './Topbar'
import { socketUrl } from './functions/socketUrl'
import { wait } from './functions/wait'
import styles from './styles.module.css'

export default function App() {
  const [state, setState] = useState(null)
  const [connection, setConnection] = useState('connecting')
  const [logText, setLogText] = useState('')
  const [tab, setTab] = useState('control')
  const [busy, setBusy] = useState(null)
  const [toast, setToast] = useState(null)
  const [hint, setHint] = useState(null)
  const toastTimer = useRef(null)

  const showToast = useCallback((message, tone = 'info') => {
    setToast({ message, tone })
    window.clearTimeout(toastTimer.current)
    toastTimer.current = window.setTimeout(() => setToast(null), 5200)
  }, [])

  useEffect(
    () => () => {
      window.clearTimeout(toastTimer.current)
    },
    [],
  )

  const refresh = useCallback(async () => {
    try {
      const snapshot = await api.state()
      setState(snapshot)
      return snapshot
    } catch {
      return null
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  useEffect(() => {
    let socket = null
    let retry = null
    let closed = false

    const connect = () => {
      socket = new WebSocket(socketUrl())

      socket.onopen = () => {
        setConnection('online')
      }

      socket.onmessage = (event) => {
        let message
        try {
          message = JSON.parse(event.data)
        } catch {
          return
        }
        if (message.type === 'log') {
          setLogText((previous) => {
            const next = previous + message.text
            return next.length > MAX_LOG_CHARS
              ? next.slice(next.length - MAX_LOG_CHARS)
              : next
          })
        } else if (message.type === 'hello' || message.type === 'status') {
          setState(message.state)
        }
      }

      socket.onerror = () => {
        socket?.close()
      }

      socket.onclose = () => {
        if (closed) return
        setConnection('offline')
        retry = window.setTimeout(connect, 1500)
      }
    }

    connect()

    return () => {
      closed = true
      window.clearTimeout(retry)
      socket?.close()
    }
  }, [])

  const run = useCallback(
    async (id, action, successMessage) => {
      setBusy(id)
      try {
        const result = await action()
        if (result?.modes) setState(result)
        if (successMessage) showToast(successMessage, 'success')
        return result
      } catch (error) {
        showToast(error.message || 'Falha na operação.', 'error')
        return null
      } finally {
        setBusy(null)
      }
    },
    [showToast],
  )

  const selectMode = useCallback(
    (mode) => {
      if (!state || state.status.running) return
      run('mode', () => api.setMode(mode))
    },
    [run, state],
  )

  const addKeys = useCallback(
    async (text) => {
      if (!state) return null
      return run('keys', () => api.setAttackKeys([...state.attack_keys, text]))
    },
    [run, state],
  )

  const removeKey = useCallback(
    (key) => {
      if (!state || state.attack_keys.length <= 1) return
      run(
        'keys',
        () =>
          api.setAttackKeys(state.attack_keys.filter((item) => item !== key)),
        null,
      )
    },
    [run, state],
  )

  const pickPoint = useCallback(async () => {
    setHint(
      'Clique no local desejado na tela. O navegador será minimizado e volta logo após o clique.',
    )
    await wait(900)
    try {
      return await run('point', api.pickPoint, 'Ponto adicionado.')
    } finally {
      setHint(null)
    }
  }, [run])

  const removePoint = useCallback(
    (index) => {
      run('point', () => api.removePoint(index))
    },
    [run],
  )

  const start = useCallback(async () => {
    const result = await run('start', api.start)
    if (result) {
      showToast(
        'Bot iniciado. Use Ativar ou pressione F6 para ligar.',
        'success',
      )
    }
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
    if (result) {
      showToast(
        result.status.active ? 'Bot ativado.' : 'Bot pausado.',
        'success',
      )
    }
  }, [run, showToast])

  if (!state) {
    return <BootScreen connection={connection} onRetry={refresh} />
  }

  const missing = state.calibration?.missing ?? []
  const tone =
    connection === 'offline'
      ? 'offline'
      : state.status.active
        ? 'active'
        : state.status.running
          ? 'paused'
          : 'idle'
  const connectionLabel =
    connection === 'online'
      ? 'Conectado em tempo real'
      : connection === 'offline'
        ? 'Reconectando…'
        : 'Conectando…'

  return (
    <div className={styles.appShell}>
      <div className={`${styles.ambient} ${styles.ambientOne}`} aria-hidden="true" />
      <div className={`${styles.ambient} ${styles.ambientTwo}`} aria-hidden="true" />

      <Topbar
        tab={tab}
        onTabChange={setTab}
        statusText={state.status.text}
        connectionLabel={connectionLabel}
        tone={tone}
        missingCount={missing.length}
      />

      <main className={styles.page}>
        {tab === 'control' ? (
          <ControlPanel
            state={state}
            busy={busy}
            onSelectMode={selectMode}
            onAddKeys={addKeys}
            onRemoveKey={removeKey}
            onPickPoint={pickPoint}
            onRemovePoint={removePoint}
            onStart={start}
            onStop={stop}
            onToggle={toggle}
            logText={logText}
            connected={connection === 'online'}
            onClearLog={() => setLogText('')}
            onOpenCalibration={() => setTab('calibration')}
          />
        ) : (
          <CalibrationPanel
            running={state.status.running}
            onRefreshState={refresh}
            showToast={showToast}
            setHint={setHint}
          />
        )}
      </main>

      <Footer />

      <Toast toast={toast} onClose={() => setToast(null)} />
      <HintOverlay text={hint} />
    </div>
  )
}
