export const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN') : ''

export const statusType = (s) => {
  if (s === 'success') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  return 'info'
}
