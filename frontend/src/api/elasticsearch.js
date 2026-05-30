import request from '@/utils/request'
import { createCrudApi } from './crud'

export const esClusterApi = {
  ...createCrudApi('/es/clusters'),
  test: (id) => request.post(`/es/clusters/${id}/test/`),
}

export const esManageApi = {
  health: () => request.get('/es/manage/health/'),
  stats: () => request.get('/es/manage/stats/'),
  nodes: () => request.get('/es/manage/nodes/'),
  indices: (params) => request.get('/es/manage/indices/', { params }),
  createIndex: (data) => request.post('/es/manage/create-index/', data),
  deleteIndex: (name) => request.post('/es/manage/delete-index/', { name }),
  closeIndex: (name) => request.post('/es/manage/close-index/', { name }),
  openIndex: (name) => request.post('/es/manage/open-index/', { name }),
  indexSettings: (name) => request.get('/es/manage/index-settings/', { params: { name } }),
  indexMappings: (name) => request.get('/es/manage/index-mappings/', { params: { name } }),
  indexDocs: (name, params) => request.get('/es/manage/index-docs/', { params: { name, ...params } }),
  searchDocs: (data) => request.post('/es/manage/search-docs/', data),
  clusterSettings: () => request.get('/es/manage/cluster-settings/'),
  shards: (name) => request.get('/es/manage/shards/', { params: { name } }),
  tasks: () => request.get('/es/manage/tasks/'),
}

export const kibanaApi = {
  info: () => request.get('/es/kibana/info/'),
  dashboards: (params) => request.get('/es/kibana/dashboards/', { params }),
  visualizations: (params) => request.get('/es/kibana/visualizations/', { params }),
  indexPatterns: () => request.get('/es/kibana/index-patterns/'),
  searches: () => request.get('/es/kibana/searches/'),
  allObjects: () => request.get('/es/kibana/all-objects/'),
}
