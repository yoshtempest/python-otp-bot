import { useEffect, useRef, useState } from 'react'
import { Terminal } from 'lucide-react'
import { downloadLog } from './functions/downloadLog'
import LogToolbar from './LogToolbar'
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

  const lines = text ? text.split('\n').length : 0

  return (
    <section className={`card ${styles.logCard}`}>
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Terminal size={17} />
          </span>
          <div>
            <h2>Log em tempo real</h2>
            <p>{lines} linha{lines === 1 ? '' : 's'} · stdout do Python</p>
          </div>
        </div>
        <LogToolbar
          connected={connected}
          hasText={Boolean(text)}
          onScrollEnd={() => setStick(true)}
          onDownload={() => downloadLog(text)}
          onClear={onClear}
        />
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
