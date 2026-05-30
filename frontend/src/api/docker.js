import request from '@/utils/request'
import { createCrudApi } from './crud'

export const dockerHostApi = {
  ...createCrudApi('/docker/hosts'),
  test: (id) => request.post(`/docker/hosts/${id}/test/`),
}

export const containerApi = {
  overview: () => request.get('/docker/containers/overview/'),
  list: (hostId, all = true) => request.get('/docker/containers/list/', { params: { host_id: hostId, all: all ? '1' : '0' } }),
  inspect: (hostId, containerId) => request.get('/docker/containers/inspect/', { params: { host_id: hostId, container_id: containerId } }),
  logs: (hostId, containerId, tail = 100) => request.get('/docker/containers/logs/', { params: { host_id: hostId, container_id: containerId, tail } }),
  stats: (hostId, containerId) => request.get('/docker/containers/stats/', { params: { host_id: hostId, container_id: containerId } }),
  start: (hostId, containerId) => request.post('/docker/containers/start/', { host_id: hostId, container_id: containerId }),
  stop: (hostId, containerId) => request.post('/docker/containers/stop/', { host_id: hostId, container_id: containerId }),
  restart: (hostId, containerId) => request.post('/docker/containers/restart/', { host_id: hostId, container_id: containerId }),
  remove: (hostId, containerId, force = false) => request.post('/docker/containers/remove/', { host_id: hostId, container_id: containerId, force }),
}

export const imageApi = {
  list: (hostId) => request.get('/docker/images/list/', { params: { host_id: hostId } }),
  inspect: (hostId, imageId) => request.get('/docker/images/inspect/', { params: { host_id: hostId, image_id: imageId } }),
  pull: (hostId, image) => request.post('/docker/images/pull/', { host_id: hostId, image }),
  remove: (hostId, imageId, force = false) => request.post('/docker/images/remove/', { host_id: hostId, image_id: imageId, force }),
}
