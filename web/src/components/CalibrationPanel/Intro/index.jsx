import { RefreshCw, TriangleAlert } from 'lucide-react'
import styles from '../styles.module.css'

export function CalibrationIntro({ cal, loading, saving, busyKey, running, error, onLoad }) {
  return (
    <>
      <section className={`card ${styles.calibrationIntro}`}>
        <div className={styles.calibrationIntroText}>
          <h2>Calibração visual</h2>
          <p>
            Abra o jogo com o painel de loot visível e o BattleMenu na tela.
            Clique em <strong>Selecionar</strong> e arraste sobre cada elemento.
            O navegador minimiza sozinho para o recorte não capturar a interface.
          </p>
          <div className={styles.calibrationSteps}>
            <span><b>1</b> Marque a borda do painel, o X e uma célula vazia.</span>
            <span><b>2</b> Marque a área do BattleMenu e capture com/sem inimigo.</span>
            <span><b>3</b> Ajuste a grade e clique em Salvar tudo.</span>
            <span><b>4</b> Para o BobbyFischer, marque as 3 imagens superiores, as 3 inferiores, a área do desafio e o botão confirmar.</span>
          </div>
        </div>
        <div className={styles.calibrationIntroSide}>
          <span className="pill pill--muted">{cal.fields.length} campos</span>
          <span className="pill pill--muted">{cal.file}</span>
          <button type="button" className={`button ${styles.buttonGhost} ${styles.buttonSm}`} onClick={onLoad} disabled={loading || saving || busyKey !== null}>
            {loading ? <span className="button-spinner" /> : <RefreshCw size={15} />}
            Recarregar
          </button>
        </div>
      </section>
      {running ? (
        <div className={`${styles.notice} ${styles.noticeWarning}`}>
          <TriangleAlert size={17} />
          O bot está em execução. As alterações salvas valem para a próxima execução; seleções na tela ficam bloqueadas até parar.
        </div>
      ) : null}
      {error ? (
        <div className={`${styles.notice} ${styles.noticeError}`}>
          <TriangleAlert size={17} />
          {error}
        </div>
      ) : null}
    </>
  )
}
