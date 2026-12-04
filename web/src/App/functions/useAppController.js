import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../api'
import { MAX_LOG_CHARS } from '../constants'
import { socketUrl } from './socketUrl'
import { wait } from './wait'

export function useAppController() {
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

  useEffect(() => () => window.clearTimeout(toastTimer.current), [])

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
      socket.onopen = () => setConnection('online')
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
            return next.length > MAX_LOG_CHARS ? next.slice(next.length - MAX_LOG_CHARS) : next
          })
        } else if (message.type === 'hello' || message.type === 'status') {
          setState(message.state)
        }
      }
      socket.onerror = () => socket?.close()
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

  return {
    state, connection, logText, tab, busy, toast, hint,
    setTab, setToast, setHint, setLogText, showToast, refresh, run, wait,
  }
}
