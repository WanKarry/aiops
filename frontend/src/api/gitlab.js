import request from '@/utils/request'

// GitLab 实例配置
export const gitlabInstanceApi = {
  list: (params) => request.get('/gitlab/instances/', { params }),
  create: (data) => request.post('/gitlab/instances/', data),
  update: (id, data) => request.patch(`/gitlab/instances/${id}/`, data),
  remove: (id) => request.delete(`/gitlab/instances/${id}/`),
  test: (id) => request.post(`/gitlab/instances/${id}/test/`),
}

// GitLab 项目
export const gitlabProjectApi = {
  list: (params) => request.get('/gitlab/projects/', { params }),
  detail: (id) => request.get(`/gitlab/projects/${id}/`),
  create: (data) => request.post('/gitlab/projects/', data),
  remove: (id) => request.delete(`/gitlab/projects/${id}/`),
  branches: (id, params) => request.get(`/gitlab/projects/${id}/branches/`, { params }),
  createBranch: (id, data) => request.post(`/gitlab/projects/${id}/branches/create/`, data),
  deleteBranch: (id, branch) => request.delete(`/gitlab/projects/${id}/branches/${encodeURIComponent(branch)}/delete/`),
  commits: (id, params) => request.get(`/gitlab/projects/${id}/commits/`, { params }),
  mergeRequests: (id, params) => request.get(`/gitlab/projects/${id}/merge-requests/`, { params }),
  createMergeRequest: (id, data) => request.post(`/gitlab/projects/${id}/merge-requests/create/`, data),
  pipelines: (id, params) => request.get(`/gitlab/projects/${id}/pipelines/`, { params }),
  repoTree: (id, params) => request.get(`/gitlab/projects/${id}/repo-tree/`, { params }),
  fileContent: (id, params) => request.get(`/gitlab/projects/${id}/file-content/`, { params }),
  members: (id) => request.get(`/gitlab/projects/${id}/members/`),
  tags: (id, params) => request.get(`/gitlab/projects/${id}/tags/`, { params }),
}
