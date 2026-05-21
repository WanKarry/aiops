import request from '@/utils/request'
import { createCrudApi } from './crud'

export const hostApi = createCrudApi('/cmdb/hosts')
export const hostGroupApi = createCrudApi('/cmdb/hostgroups')

// Hosts - 特殊接口
export const exportHosts = (ids) => request.post('/cmdb/hosts/export/', { ids }, { responseType: 'blob' })
export const importHosts = (file) => {
  const fd = new FormData()
  fd.append('file', file)
  return request.post('/cmdb/hosts/import/', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
}
export const downloadHostTemplate = () => request.get('/cmdb/hosts/template/', { responseType: 'blob' })

export const testSSH = (hostId) => request.post(`/terminal/test/${hostId}/`)
