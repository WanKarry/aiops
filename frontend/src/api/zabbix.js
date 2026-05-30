import request from '@/utils/request'
import { createCrudApi } from './crud'

export const zabbixInstanceApi = {
  ...createCrudApi('/zabbix/instances'),
  test: (id) => request.post(`/zabbix/instances/${id}/test/`),
}

export const zabbixHostApi = {
  list: (params) => request.get('/zabbix/hosts/', { params }),
  detail: (hostId) => request.get(`/zabbix/hosts/${hostId}/`),
  search: (ip) => request.get('/zabbix/hosts/search/', { params: { ip } }),
  graphs: (hostId) => request.get(`/zabbix/hosts/${hostId}/graphs/`),
  graphImage: (graphId, params) => request.get(`/zabbix/hosts/graph-image/${graphId}/`, { params }),
  items: (hostId, params) => request.get(`/zabbix/hosts/${hostId}/items/`, { params }),
  history: (hostId, params) => request.get(`/zabbix/hosts/${hostId}/history/`, { params }),
  linkHost: (cmdbHostId, zabbixHostId) => request.post('/zabbix/hosts/link-host/', { cmdb_host_id: cmdbHostId, zabbix_host_id: zabbixHostId }),
  unlinkHost: (cmdbHostId) => request.post('/zabbix/hosts/unlink-host/', { cmdb_host_id: cmdbHostId }),
  hostgroups: () => request.get('/zabbix/hosts/hostgroups/'),
  createHost: (data) => request.post('/zabbix/hosts/create-host/', data),
  deleteHosts: (hostids) => request.post('/zabbix/hosts/delete-hosts/', { hostids }),
  syncToZabbix: (data) => request.post('/zabbix/hosts/sync-to-zabbix/', data),
  syncFromZabbix: () => request.post('/zabbix/hosts/sync-from-zabbix/'),
  problems: (hostId, params) => request.get(`/zabbix/hosts/${hostId}/problems/`, { params }),
  latestData: (hostId, params) => request.get(`/zabbix/hosts/${hostId}/latest-data/`, { params }),
  toggleStatus: (hostId, status) => request.post(`/zabbix/hosts/${hostId}/toggle-status/`, { status }),
}
