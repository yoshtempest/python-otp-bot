import { useEffect, useRef, useState } from 'react'
import { DownloadIcon, RefreshIcon, TerminalIcon, TrashIcon } from '../../icons'
import styles from './styles.module.css'

export default function LogPanel({ text, connected, onClear }) {
  const consoleRef = useRef(null)
  const [stick, setStick] = useState(true)

  useEffect(() => {
    const node = consoleRef.current
    if (!node || !stick) return
    node.scrollTop = node.scrollHeight
  }, [text, stick])

  const handleScroll = () => {
    const node = consoleRef.current
    if (!node) return
    const distance = node.scrollHeight - node.scrollTop - node.clientHeight
    setStick(distance < 32)
  }

  const download = () => {
    const blob = new Blob([text || ''], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `otp-bot-log-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.txt`
    anchor.click()
    URL.revokeObjectURL(url)
  }

  const lines = text ? text.split('\n').length : 0

  return (
    <section className={`card ${styles.logCard}`}>
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <TerminalIcon size={17} />
          </span>
          <div>
            <h2>Log em tempo real</h2>
            <p>{lines} linha{lines === 1 ? '' : 's'} · stdout do Python</p>
          </div>
        </div>
        <div className={styles.logCardTools}>
          <span className={`${styles.livePill} ${connected ? styles.isLive : ''}`}>
            <span className={styles.livePillDot} />
            {connected ? 'ao vivo' : 'offline'}
          </span>
          <button
            type="button"
            className="icon-button"
            onClick={() => {
              setStick(true)
            }}
            title="Rolar para o fim"
            aria-label="Rolar para o fim"
          >
            <RefreshIcon size={16} />
          </button>
          <button
            type="button"
            className="icon-button"
            onClick={download}
            title="Baixar log"
            aria-label="Baixar log"
            disabled={!text}
          >
            <DownloadIcon size={16} />
          </button>
          <button
            type="button"
            className="icon-button"
            onClick={onClear}
            title="Limpar log"
            aria-label="Limpar log"
            disabled={!text}
          >
            <TrashIcon size={16} />
          </button>
        </div>
      </header>

      <div className={styles.logCardShell}>
        <pre
          ref={consoleRef}
          className={styles.logConsole}
          onScroll={handleScroll}
          aria-label="Saída do bot"
        >
          {text ||
            'Aguardando a saída do bot…\n\nDica: iniciar o bot abre a thread em Python; o log aparece aqui em tempo real.\n'}
        </pre>
        {!stick && text ? (
          <button
            type="button"
            className={styles.logCardJump}
            onClick={() => setStick(true)}
          >
            Rolar para o fim
          </button>
        ) : null}
      </div>
    </section>
  )
}
