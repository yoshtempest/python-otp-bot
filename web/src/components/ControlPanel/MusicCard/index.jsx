import { Music2, Trash2 } from 'lucide-react'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export default function MusicCard({ state, busy, onPickMusic, onClearMusic }) {
  const music = state.music ?? { name: null, available: false }
  const loading = busy === 'music'
  const hasMusic = Boolean(music.name)

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <Music2 size={17} />
          </span>
          <div>
            <h2>Música de fundo</h2>
            <p>Toca em loop enquanto o bot está ativo</p>
          </div>
        </div>
        <span className="pill pill--muted">
          {loading ? 'Selecionando…' : hasMusic ? 'Definida' : 'Sem música'}
        </span>
      </header>

      <div className={styles.musicRow}>
        <div className={styles.musicInfo}>
          <strong>{hasMusic ? music.name : 'Nenhuma música definida'}</strong>
          <span>
            {hasMusic
              ? music.available
                ? 'Arquivo local selecionado para tocar em loop'
                : 'Arquivo não encontrado no caminho salvo'
              : 'Clique em Definir música para escolher um .mp3 ou .m4a'}
          </span>
        </div>
        <div className={styles.musicActions}>
          <button
            type="button"
            className="button button--secondary"
            onClick={onPickMusic}
            disabled={loading}
          >
            {loading ? <Spinner /> : <Music2 size={15} />}
            {hasMusic ? 'Trocar música' : 'Definir música'}
          </button>
          {hasMusic ? (
            <button
              type="button"
              className="button button--secondary"
              onClick={onClearMusic}
              disabled={loading}
              aria-label="Remover música de fundo"
            >
              <Trash2 size={15} />
              Remover
            </button>
          ) : null}
        </div>
      </div>

      <p className="card__footnote">
        A janela de seleção abre na pasta Downloads. São aceitos arquivos .mp3 e .m4a.
      </p>
    </section>
  )
}
