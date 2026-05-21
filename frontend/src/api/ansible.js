import request from '@/utils/request'
import { createCrudApi } from './crud'

export const ansibleHostApi = createCrudApi('/ansible/ansible-hosts')
export const credentialApi = createCrudApi('/ansible/credentials')
export const inventoryApi = createCrudApi('/ansible/inventories')
export const playbookApi = createCrudApi('/ansible/playbooks')
export const executionApi = createCrudApi('/ansible/executions')

// Ansible Hosts - 特殊接口
export const testAnsibleHost = (id) => request.post(`/ansible/ansible-hosts/${id}/test/`)

// Inventories - 特殊接口
export const syncInventory = (id, data) => request.post(`/ansible/inventories/${id}/sync/`, data)
export const generateInventoryFromCMDB = (data) => request.post('/ansible/inventories/generate-from-cmdb/', data)

// Task Executions - 特殊接口
export const getExecution = (id) => request.get(`/ansible/executions/${id}/`)
export const runAdHoc = (data) => request.post('/ansible/executions/run-adhoc/', data)
export const runPlaybook = (data) => request.post('/ansible/executions/run-playbook/', data)
