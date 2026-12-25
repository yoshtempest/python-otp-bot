import { Brain, Camera, FlaskConical, ScanEye } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../../../api'
import { Spinner } from '../../Spinner'
import styles from '../styles.module.css'

export default function BobbyDatasetCard({ busy, showToast }) {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [capturing, setCapturing] = useState(false)
  const [training, setTraining] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const data = await api.bobbyDataset()
      setStatus(data)
    } catch (err) {
      // silencioso no polling
      setStatus((prev) => prev ?? { error: err.message })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const id = window.setInterval(load, 1500)
    return () => window.clearInterval(id)
  }, [])

  async function capture() {
    setCapturing(true)
    try {
      const result = await api.bobbyCapture()
      showToast(`Recorte salvo (${result.count}/${result.target}).${result.mutations ? ' Mutações geradas.' : ''}`, 'success')
      await load()
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setCapturing(false)
    }
  }

  async function mutate() {
    setCapturing(true)
    try {
      const result = await api.bobbyMutations()
      showToast(`Mutações geradas: +${result.mutations_created} (total ${result.mutations_total}).`, 'success')
      await load()
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setCapturing(false)
    }
  }

  async function train() {
    setTraining(true)
    try {
      const result = await api.bobbyTrain()
      const acc = result.accuracy != null ? ` (validação ${Math.round(result.accuracy * 100)}%)` : ''
      showToast(`Modelo treinado com ${result.pos_count} positivos e ${result.neg_count} negativos${acc}.`, 'success')
      await load()
    } catch (err) {
      showToast(err.message, 'error')
    } finally {
      setTraining(false)
    }
  }

  const visible = !!status?.visible
  const count = status?.count ?? 0
  const target = status?.target ?? 10
  const ready = !!status?.ready_for_mutations
  const model = status?.model
  const modelReady = !!model?.available
  const modelAcc = model?.accuracy != null ? `${Math.round(model.accuracy * 100)}%` : 'n/d'
  const modelRaw = model?.raw_accuracy != null ? `${Math.round(model.raw_accuracy * 100)}%` : 'n/d'
  const modelNeg = model?.neg_accuracy != null ? `${Math.round(model.neg_accuracy * 100)}%` : 'n/d'

  return (
    <section className="card">
      <header className="card__header">
        <div className="card__title">
          <span className="icon-chip">
            <ScanEye size={17} />
          </span>
          <div>
            <h2>BobbyFischer - dataset</h2>
            <p>Detecta o captcha e salva recortes da região calibrada.</p>
          </div>
        </div>
        <span className={`pill ${visible ? 'pill--ok' : 'pill--muted'}`}>
          {visible ? 'captcha detectado' : 'sem captcha'}
        </span>
      </header>

      <div style={{ display: 'grid', gap: 10 }}>
        <div style={{ fontSize: 13, opacity: 0.9 }}>
          <div><strong>Recortes:</strong> {count}/{target} {ready ? '(pronto para mutações)' : ''}</div>
          <div style={{ opacity: 0.8 }}>{status?.detail || (loading ? 'Verificando...' : 'Sem status.')}</div>
          {status?.region ? <div style={{ opacity: 0.7 }}>Região: [{status.region.join(', ')}]</div> : <div style={{ opacity: 0.7 }}>Calibre "Bobby: área do desafio" na aba Calibração.</div>}
          <div style={{ opacity: 0.85, marginTop: 4 }}>
            <strong>Modelo:</strong>{' '}
            {modelReady
              ? `treinado em ${model.created_at} — validação ${modelAcc} (positivas ${modelRaw}, negativas ${modelNeg})`
              : 'não treinado'}
          </div>
          {modelReady ? (
            <div style={{ opacity: 0.65, fontSize: 12 }}>
              Referências: {model.pos_count} positivas / {model.neg_count} negativas{model.enabled === false ? ' (desabilitado em config/bobby.py)' : ''}
            </div>
          ) : null}
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button
            type="button"
            className={`button ${visible ? 'button--primary' : 'button--secondary'}`}
            onClick={capture}
            disabled={capturing || !!busy || !status?.region}
            title={visible ? 'Captcha detectado: capturar recorte agora' : 'Captura o recorte da região do desafio'}
          >
            {capturing ? <Spinner /> : <Camera size={16} />}
            {visible ? 'Capturar recorte (detectado)' : 'Capturar recorte'}
          </button>
          <button
            type="button"
            className="button button--secondary"
            onClick={mutate}
            disabled={capturing || !!busy || count === 0}
            title="Gera mutações das imagens já capturadas"
          >
            <FlaskConical size={16} />
            Gerar mutações
          </button>
          <button
            type="button"
            className="button button--primary"
            onClick={train}
            disabled={training || capturing || !!busy || !ready}
            title="Treina o modelo kNN com os recortes e as mutações"
          >
            {training ? <Spinner /> : <Brain size={16} />}
            Treinar modelo
          </button>
        </div>

        <p className="card__footnote">
          Com o BobbyFischer ativo, cada captcha detectado é salvo automaticamente. O botão captura manualmente e fica destacado quando o captcha aparece. Ao chegar em {target} imagens, as mutações são geradas automaticamente. Depois de capturar e gerar mutações, clique em "Treinar modelo": o bot passa a usar o modelo treinado e cai no detector antigo quando ficar incerto.
        </p>
      </div>
    </section>
  )
}
