import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

request.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      if (status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        router.push('/login')
        ElMessage.error('登录已过期，请重新登录')
      } else if (status === 400) {
        let msg = ''
        if (data.detail) {
          msg = data.detail
        } else if (typeof data === 'object') {
          const fieldLabels = {
            username: '用户名', password: '密码', password_confirm: '确认密码',
            email: '邮箱', phone: '手机号', hostname: '主机名', ip_address: 'IP地址',
            port: 'SSH端口', ssh_user: 'SSH用户', ssh_password: 'SSH密码',
            ssh_key: 'SSH私钥', os_type: '系统', name: '名称', description: '描述',
            non_field_errors: '错误',
          }
          msg = Object.entries(data)
            .map(([key, val]) => {
              const label = fieldLabels[key] || key
              const errors = Array.isArray(val) ? val.join('; ') : val
              return `【${label}】${errors}`
            })
            .join('\n')
        } else {
          msg = '请求错误'
        }
        ElMessage({ type: 'error', message: msg, dangerouslyUseHTMLString: false, duration: 5000 })
      } else if (status === 403) {
        ElMessage.error('没有操作权限')
      } else if (status === 500) {
        ElMessage.error('服务器内部错误')
      }
    } else {
      ElMessage.error('网络连接失败')
    }
    return Promise.reject(error)
  }
)

export default request
