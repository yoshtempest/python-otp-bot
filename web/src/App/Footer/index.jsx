import styles from '../styles.module.css'

export default function Footer() {
  return (
    <footer className={styles.footer}>
      <span>Interface React servida pela API Python local</span>
      <span className={styles.footerKeys}>
        <kbd>F6</kbd> ativar/pausar
        <kbd>ESC</kbd> encerrar
      </span>
    </footer>
  )
}
