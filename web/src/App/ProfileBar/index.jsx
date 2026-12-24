import { Camera, Check, Pencil, User, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Spinner } from '../../components/Spinner'
import styles from './styles.module.css'

const DEFAULT_PROFILE = {
  nickname: 'Jogador',
  level: 1,
  xp: 0,
  xp_required: 10,
  total_xp: 0,
  avatar_url: null,
}

const MAX_AVATAR_BYTES = 4 * 1024 * 1024
const NICKNAME_MAX_LENGTH = 32

export default function ProfileBar({
  profile,
  busy,
  onUpdateNickname,
  onUpdateAvatar,
  showToast,
}) {
  const data = { ...DEFAULT_PROFILE, ...(profile ?? {}) }
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(data.nickname)
  const [avatarBroken, setAvatarBroken] = useState(false)
  const inputRef = useRef(null)
  const fileRef = useRef(null)

  useEffect(() => {
    if (!editing) setDraft(data.nickname)
  }, [data.nickname, editing])

  useEffect(() => {
    setAvatarBroken(false)
  }, [data.avatar_url])

  useEffect(() => {
    if (editing) {
      inputRef.current?.focus()
      inputRef.current?.select()
    }
  }, [editing])

  const startEditing = () => {
    setDraft(data.nickname)
    setEditing(true)
  }

  const cancelEditing = () => {
    setDraft(data.nickname)
    setEditing(false)
  }

  const submitNickname = async (event) => {
    event.preventDefault()
    if (busy === 'profile') return
    const value = draft.trim()
    if (!value) {
      showToast('Informe um apelido.', 'info')
      return
    }
    if (value === data.nickname) {
      setEditing(false)
      return
    }
    const result = await onUpdateNickname(value)
    if (result) setEditing(false)
  }

  const handleFile = (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (!file.type.startsWith('image/')) {
      showToast('Escolha um arquivo de imagem.', 'error')
      return
    }
    if (file.size > MAX_AVATAR_BYTES) {
      showToast('A imagem deve ter no máximo 4 MB.', 'error')
      return
    }
    const reader = new FileReader()
    reader.onload = async () => {
      if (typeof reader.result === 'string') await onUpdateAvatar(reader.result)
    }
    reader.onerror = () => showToast('Não foi possível ler a imagem.', 'error')
    reader.readAsDataURL(file)
  }

  const required = Math.max(1, Number(data.xp_required) || 1)
  const xp = Math.max(0, Number(data.xp) || 0)
  const percent = Math.min(100, Math.max(0, (xp / required) * 100))
  const uploading = busy === 'avatar'
  const savingName = busy === 'profile'

  return (
    <section className={styles.profileBar} aria-label="Perfil do usuário">
      <div className={styles.inner}>
        <button
          type="button"
          className={styles.avatarButton}
          onClick={() => fileRef.current?.click()}
          disabled={uploading}
          aria-label="Trocar foto de perfil"
          title="Trocar foto de perfil"
        >
          {data.avatar_url && !avatarBroken ? (
            <img
              className={styles.avatarImage}
              src={data.avatar_url}
              alt={`Foto de perfil de ${data.nickname}`}
              onError={() => setAvatarBroken(true)}
            />
          ) : (
            <span className={styles.avatarFallback} aria-hidden="true">
              <User size={28} />
            </span>
          )}
          <span className={styles.avatarBadge} aria-hidden="true">
            {uploading ? <Spinner /> : <Camera size={13} />}
          </span>
        </button>
        <input
          ref={fileRef}
          className={styles.fileInput}
          type="file"
          accept="image/*"
          onChange={handleFile}
          tabIndex={-1}
          aria-hidden="true"
        />

        <div className={styles.details}>
          <div className={styles.headline}>
            {editing ? (
              <form className={styles.editForm} onSubmit={submitNickname}>
                <label className={styles.srOnly} htmlFor="profile-nickname">
                  Apelido
                </label>
                <input
                  id="profile-nickname"
                  ref={inputRef}
                  className={styles.input}
                  value={draft}
                  maxLength={NICKNAME_MAX_LENGTH}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Escape') cancelEditing()
                  }}
                  disabled={savingName}
                  autoComplete="off"
                />
                <button
                  type="submit"
                  className={styles.actionButton}
                  disabled={savingName}
                  aria-label="Salvar apelido"
                  title="Salvar apelido"
                >
                  {savingName ? <Spinner /> : <Check size={15} />}
                </button>
                <button
                  type="button"
                  className={styles.actionButton}
                  onClick={cancelEditing}
                  disabled={savingName}
                  aria-label="Cancelar edição do apelido"
                  title="Cancelar"
                >
                  <X size={15} />
                </button>
              </form>
            ) : (
              <>
                <strong className={styles.nickname}>{data.nickname}</strong>
                <button
                  type="button"
                  className={styles.editButton}
                  onClick={startEditing}
                  aria-label="Editar apelido"
                  title="Editar apelido"
                >
                  <Pencil size={14} />
                </button>
              </>
            )}
          </div>

          <div className={styles.xpRow}>
            <span className={styles.level}>Nível {data.level}</span>
            <div
              className={styles.xpTrack}
              role="progressbar"
              aria-label={`Experiência do nível ${data.level}`}
              aria-valuemin={0}
              aria-valuemax={required}
              aria-valuenow={xp}
              title={`XP total: ${data.total_xp}`}
            >
              <div className={styles.xpFill} style={{ width: `${percent}%` }} />
            </div>
            <span className={styles.xpText}>
              {xp} / {required} XP
            </span>
          </div>
          <p className={styles.hint}>Ganhe 1 XP por segundo com o bot ativo.</p>
        </div>
      </div>
    </section>
  )
}
