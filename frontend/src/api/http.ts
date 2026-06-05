import axios from 'axios'

/** 普通接口（秒级） */
export const TIMEOUT_DEFAULT_MS = 120_000

/** 离线视频分析：CPU 推理可能远超 2 分钟 */
export const TIMEOUT_ANALYZE_MS = 30 * 60 * 1000

export const http = axios.create({
  baseURL: '',
  timeout: TIMEOUT_DEFAULT_MS,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('sp_token')
  if (token) {
    config.headers = config.headers ?? {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (r) => r,
  (err) => {
    const status = err?.response?.status
    if (status === 401) {
      localStorage.removeItem('sp_token')
      if (!location.hash.includes('login')) location.hash = '#/login'
    }
    return Promise.reject(err)
  },
)
