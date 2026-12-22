import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 20000
})

// 请求拦截：统一带上令牌
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：拆开统一响应结构，只把 data 交给业务层
request.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body.code !== 'undefined') {
      if (body.code === 0) {
        return body.data
      }
      ElMessage.error(body.message || '请求失败')
      return Promise.reject(new Error(body.message || '请求失败'))
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    const message = error.response?.data?.message

    if (status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.warning(message || '登录已过期，请重新登录')
      if (router.currentRoute.value.name !== 'Login') {
        router.push({ name: 'Login' })
      }
    } else if (status === 422) {
      ElMessage.error(message || '参数校验失败')
    } else if (!error.response) {
      ElMessage.error('无法连接后端服务，请确认后端已启动')
    } else {
      ElMessage.error(message || `请求失败（${status}）`)
    }
    return Promise.reject(error)
  }
)

export default request
