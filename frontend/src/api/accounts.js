import request from '@/utils/request'
import { createCrudApi } from './crud'

export const login = (data) => request.post('/accounts/login/', data)
export const register = (data) => request.post('/accounts/register/', data)
export const getProfile = () => request.get('/accounts/profile/')
export const getAllPermissions = () => request.get('/accounts/permissions/')

export const userApi = createCrudApi('/accounts/users')
export const userGroupApi = createCrudApi('/accounts/usergroups')
export const roleApi = createCrudApi('/accounts/roles')
