export function formatValue(field) {
  if (!Array.isArray(field.value)) return 'não medido'
  const [x, y, width, height] = field.value
  if (field.mode === 'point') {
    return `x ${x} · y ${y}`
  }
  return `${width} × ${height} px · em (${x}, ${y})`
}