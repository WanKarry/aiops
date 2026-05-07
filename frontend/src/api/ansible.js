import request from '@/utils/request'

// Ansible Hosts
export const getAnsibleHosts = (params) => request.get('/ansible/ansible-hosts/', { params })
export const getAllAnsibleHosts = () => request.get('/ansible/ansible-hosts/all/')
export const createAnsibleHost = (data) => request.post('/ansible/ansible-hosts/', data)
export const updateAnsibleHost = (id, data) => request.patch(`/ansible/ansible-hosts/${id}/`, data)
export const deleteAnsibleHost = (id) => request.delete(`/ansible/ansible-hosts/${id}/`)
export const testAnsibleHost = (id) => request.post(`/ansible/ansible-hosts/${id}/test/`)
export const batchDeleteAnsibleHosts = (ids) => request.post('/ansible/ansible-hosts/batch-delete/', { ids })

// Credentials
export const getCredentials = (params) => request.get('/ansible/credentials/', { params })
export const getAllCredentials = () => request.get('/ansible/credentials/all/')
export const createCredential = (data) => request.post('/ansible/credentials/', data)
export const updateCredential = (id, data) => request.patch(`/ansible/credentials/${id}/`, data)
export const deleteCredential = (id) => request.delete(`/ansible/credentials/${id}/`)
export const batchDeleteCredentials = (ids) => request.post('/ansible/credentials/batch-delete/', { ids })

// Inventories
export const getInventories = (params) => request.get('/ansible/inventories/', { params })
export const getAllInventories = () => request.get('/ansible/inventories/all/')
export const createInventory = (data) => request.post('/ansible/inventories/', data)
export const updateInventory = (id, data) => request.patch(`/ansible/inventories/${id}/`, data)
export const deleteInventory = (id) => request.delete(`/ansible/inventories/${id}/`)
export const syncInventory = (id, data) => request.post(`/ansible/inventories/${id}/sync/`, data)
export const generateInventoryFromCMDB = (data) => request.post('/ansible/inventories/generate-from-cmdb/', data)
export const batchDeleteInventories = (ids) => request.post('/ansible/inventories/batch-delete/', { ids })

// Playbooks
export const getPlaybooks = (params) => request.get('/ansible/playbooks/', { params })
export const getAllPlaybooks = () => request.get('/ansible/playbooks/all/')
export const createPlaybook = (data) => request.post('/ansible/playbooks/', data)
export const updatePlaybook = (id, data) => request.patch(`/ansible/playbooks/${id}/`, data)
export const deletePlaybook = (id) => request.delete(`/ansible/playbooks/${id}/`)
export const batchDeletePlaybooks = (ids) => request.post('/ansible/playbooks/batch-delete/', { ids })

// Task Executions
export const getExecutions = (params) => request.get('/ansible/executions/', { params })
export const getExecution = (id) => request.get(`/ansible/executions/${id}/`)
export const runAdHoc = (data) => request.post('/ansible/executions/run-adhoc/', data)
export const runPlaybook = (data) => request.post('/ansible/executions/run-playbook/', data)
export const batchDeleteExecutions = (ids) => request.post('/ansible/executions/batch-delete/', { ids })
