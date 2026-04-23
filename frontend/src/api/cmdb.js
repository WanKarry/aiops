import request from '@/utils/request'

export const getHosts = (params) => request.get('/cmdb/hosts/', { params })
export const getAllHosts = () => request.get('/cmdb/hosts/all/')
export const createHost = (data) => request.post('/cmdb/hosts/', data)
export const updateHost = (id, data) => request.patch(`/cmdb/hosts/${id}/`, data)
export const deleteHost = (id) => request.delete(`/cmdb/hosts/${id}/`)

export const getHostGroups = (params) => request.get('/cmdb/hostgroups/', { params })
export const getAllHostGroups = () => request.get('/cmdb/hostgroups/all/')
export const createHostGroup = (data) => request.post('/cmdb/hostgroups/', data)
export const updateHostGroup = (id, data) => request.patch(`/cmdb/hostgroups/${id}/`, data)
export const deleteHostGroup = (id) => request.delete(`/cmdb/hostgroups/${id}/`)

export const testSSH = (hostId) => request.post(`/terminal/test/${hostId}/`)
