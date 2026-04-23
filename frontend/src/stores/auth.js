import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getProfile } from '@/api/accounts'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const isLoggedIn = ref(!!localStorage.getItem('access_token'))

  const setTokens = (access, refresh) => {
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
    isLoggedIn.value = true
  }

  const fetchProfile = async () => {
    try {
      const res = await getProfile()
      user.value = res.data
    } catch {
      user.value = null
    }
  }

  const logout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    user.value = null
    isLoggedIn.value = false
  }

  return { user, isLoggedIn, setTokens, fetchProfile, logout }
})
