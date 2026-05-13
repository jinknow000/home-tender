<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px; height: calc(100vh - 56px); display: flex; flex-direction: column">
    <div style="flex: 1; overflow-y: auto; padding: 16px 0" ref="chatContainer">
      <div v-if="messages.length === 0" style="text-align: center; color: #999; margin-top: 120px">
        <n-text depth="3">开始对话，描述你的家庭问题吧</n-text>
      </div>
      <div v-for="(msg, idx) in messages" :key="idx" style="margin-bottom: 16px">
        <div v-if="msg.role === 'system'" style="text-align: center; margin: 8px 0">
          <n-tag size="small" type="info">{{ msg.content }}</n-tag>
        </div>
        <div v-else :style="{ display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }">
          <n-card :style="{ maxWidth: '70%', background: msg.role === 'user' ? '#e8f4fd' : '#f5f5f5' }" size="small">
            <div style="white-space: pre-wrap; word-break: break-word">{{ msg.content }}</div>
            <div v-if="msg.sources && msg.sources.length" style="margin-top: 8px; font-size: 12px; color: #999">
              来源: {{ msg.sources.map((s: any) => s.document_name).join(', ') }}
            </div>
          </n-card>
        </div>
      </div>
    </div>
    <div style="padding: 12px 0; border-top: 1px solid #eee">
      <n-input
        v-model:value="inputText"
        placeholder="输入你的问题..."
        size="large"
        @keydown.enter="sendMessage"
      >
        <template #suffix>
          <n-button type="primary" @click="sendMessage" :loading="sending">发送</n-button>
        </template>
      </n-input>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useAppStore } from '../stores/app'
import { api, createChatSSE } from '../api'

interface Message {
  role: string
  content: string
  sources?: any[]
}

const store = useAppStore()
const messages = ref<Message[]>([])
const inputText = ref('')
const sending = ref(false)
const chatContainer = ref<HTMLElement>()

onMounted(async () => {
  if (!store.sessionId) {
    const session = await api.createSession()
    store.setSessionId(session.id)
  }
})

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || sending.value) return
  inputText.value = ''
  sending.value = true

  messages.value.push({ role: 'user', content: text })

  let currentAssistantContent = ''

  await createChatSSE(store.sessionId, text, (event, data) => {
    switch (event) {
      case 'thinking':
        messages.value.push({ role: 'system', content: data.message || '思考中...' })
        break
      case 'token':
        currentAssistantContent += data.text
        const lastMsg = messages.value[messages.value.length - 1]
        if (lastMsg && lastMsg.role === 'assistant') {
          lastMsg.content = currentAssistantContent
        } else {
          messages.value.push({ role: 'assistant', content: currentAssistantContent })
        }
        break
      case 'source':
        // Find the last assistant message and attach sources
        for (let i = messages.value.length - 1; i >= 0; i--) {
          if (messages.value[i].role === 'assistant') {
            messages.value[i].sources = data.sources
            break
          }
        }
        break
      case 'done':
        break
      case 'error':
        messages.value.push({ role: 'system', content: '错误: ' + data.message })
        break
      case 'tool_call':
        messages.value.push({ role: 'system', content: '正在调用工具: ' + data.tool })
        break
      case 'tool_result':
        messages.value.push({ role: 'system', content: '工具结果: ' + (typeof data.result === 'string' ? data.result : JSON.stringify(data.result)) })
        break
    }
    nextTick(() => {
      if (chatContainer.value) {
        chatContainer.value.scrollTop = chatContainer.value.scrollHeight
      }
    })
  })

  sending.value = false
  store.triggerTaskRefresh()
}
</script>
