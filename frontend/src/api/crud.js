import request from '@/utils/request'

/**
 * 创建标准 CRUD API
 * @param {string} basePath - 资源基础路径，如 '/accounts/users'
 * @returns {object} 包含 list/all/create/update/remove/batchDelete 方法的对象
 */
export function createCrudApi(basePath) {
  return {
    list: (params) => request.get(`${basePath}/`, { params }),
    all: () => request.get(`${basePath}/all/`),
    create: (data) => request.post(`${basePath}/`, data),
    update: (id, data) => request.patch(`${basePath}/${id}/`, data),
    remove: (id) => request.delete(`${basePath}/${id}/`),
    batchDelete: (ids) => request.post(`${basePath}/batch-delete/`, { ids }),
  }
}
