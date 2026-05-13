import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sessionId = ref(localStorage.getItem('session_id') || '')
  const refreshTasksTrigger = ref(0)

  function setSessionId(id: string) {
    sessionId.value = id
    localStorage.setItem('session_id', id)
  }

  function triggerTaskRefresh() {
    refreshTasksTrigger.value++
  }

  return { sessionId, refreshTasksTrigger, setSessionId, triggerTaskRefresh }
})
