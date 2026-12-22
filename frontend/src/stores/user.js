import { defineStore } from 'pinia'
import { login as loginApi, fetchMe } from '@/api/auth'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),

  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    displayName: (state) => state.user?.nickname || state.user?.username || '未登录'
  },

  actions: {
    async login(payload) {
      const data = await loginApi(payload)
      this.setSession(data)
      return data
    },

    setSession(data) {
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
    },

    async loadProfile() {
      if (!this.token) return null
      const user = await fetchMe()
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
      return user
    },

    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
