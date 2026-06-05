import { defineStore } from 'pinia'
import { ref } from 'vue'
import { http } from '../api/http'

export const useAuthStore = defineStore('auth', () => {
  const username = ref<string | null>(localStorage.getItem('sp_username'))
  const role = ref<string | null>(localStorage.getItem('sp_role'))

  async function login(payload: { username: string; password: string; captcha?: string }) {
    const { data } = await http.post('/api/auth/login', payload)
    if (!data.ok) throw new Error(data.msg || '登录失败')
    localStorage.setItem('sp_token', data.token)
    localStorage.setItem('sp_username', data.username)
    localStorage.setItem('sp_role', data.role)
    username.value = data.username
    role.value = data.role
  }

  async function logout() {
    try {
      await http.post('/api/auth/logout')
    } catch {
      // ignore
    }
    localStorage.removeItem('sp_token')
    localStorage.removeItem('sp_username')
    localStorage.removeItem('sp_role')
    username.value = null
    role.value = null
  }

  function isAuthed() {
    return !!localStorage.getItem('sp_token')
  }

  return { username, role, login, logout, isAuthed }
})
