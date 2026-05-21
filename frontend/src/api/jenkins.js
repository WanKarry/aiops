import request from '@/utils/request'
import { createCrudApi } from './crud'

export const jenkinsInstanceApi = {
  ...createCrudApi('/jenkins/instances'),
  test: (id) => request.post(`/jenkins/instances/${id}/test/`),
}

export const jenkinsJobApi = {
  list: (params) => request.get('/jenkins/jobs/', { params }),
  detail: (name) => request.get(`/jenkins/jobs/${encodeURIComponent(name)}/`),
  build: (name) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/build/`),
  buildWithParams: (name, parameters) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/build-with-params/`, { parameters }),
  buildInfo: (name, number) => request.get(`/jenkins/jobs/${encodeURIComponent(name)}/builds/${number}/`),
  consoleOutput: (name, number) => request.get(`/jenkins/jobs/${encodeURIComponent(name)}/builds/${number}/console/`),
  stopBuild: (name, number) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/builds/${number}/stop/`),
  enable: (name) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/enable/`),
  disable: (name) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/disable/`),
  deleteJob: (name) => request.post(`/jenkins/jobs/${encodeURIComponent(name)}/delete/`),
  configXml: (name) => request.get(`/jenkins/jobs/${encodeURIComponent(name)}/config/`),
}
