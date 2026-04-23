import request from '@/utils/request'

export const login = (data) => request.post('/accounts/login/', data)
export const register = (data) => request.post('/accounts/register/', data)
export const getProfile = () => request.get('/accounts/profile/')

export const getUsers = (params) => request.get('/accounts/users/', { params })
export const getAllUsers = () => request.get('/accounts/users/all/')
export const createUser = (data) => request.post('/accounts/users/', data)
export const updateUser = (id, data) => request.patch(`/accounts/users/${id}/`, data)
export const deleteUser = (id) => request.delete(`/accounts/users/${id}/`)
export const batchDeleteUsers = (ids) => request.post('/accounts/users/batch-delete/', { ids })

export const getUserGroups = (params) => request.get('/accounts/usergroups/', { params })
export const getAllUserGroups = () => request.get('/accounts/usergroups/all/')
export const createUserGroup = (data) => request.post('/accounts/usergroups/', data)
export const updateUserGroup = (id, data) => request.patch(`/accounts/usergroups/${id}/`, data)
export const deleteUserGroup = (id) => request.delete(`/accounts/usergroups/${id}/`)
export const batchDeleteUserGroups = (ids) => request.post('/accounts/usergroups/batch-delete/', { ids })
