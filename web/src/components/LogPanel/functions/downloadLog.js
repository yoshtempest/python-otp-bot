export function downloadLog(text) {
  const blob = new Blob([text || ''], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `otp-bot-log-${new Date()
    .toISOString()
    .slice(0, 19)
    .replace(/[:T]/g, '-')}.txt`
  anchor.click()
  URL.revokeObjectURL(url)
}
