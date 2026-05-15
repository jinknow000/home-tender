<template>
  <div class="chat-view">
    <div class="messages" ref="msgList">
      <div v-if="messages.length === 0" class="empty-hint">开始对话，描述你的家庭问题吧</div>
      <div v-for="(msg, idx) in messages" :key="idx" :class="['msg-row', msg.role]">
        <div v-if="msg.role === 'system'" class="msg-system">{{ msg.content }}</div>
        <div v-else :class="['msg-bubble', msg.role]">
          <div class="msg-text">{{ msg.content }}</div>
          <div v-if="msg.sources && msg.sources.length" class="msg-sources">
            来源: {{ msg.sources.map(s => s.document_name).join(', ') }}
          </div>
        </div>
      </div>
      <div v-if="errorMsg" class="msg-error">{{ errorMsg }}</div>
    </div>
    <div class="input-area">
      <input
        v-model="inputText"
        class="chat-input"
        placeholder="输入你的问题，按 Enter 发送..."
        @keydown.enter="sendMessage"
        :disabled="sending"
      />
      <button class="send-btn" @click="sendMessage" :disabled="sending">
        {{ sending ? '发送中...' : '发送' }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useAppStore } from '../stores/app'
import { api, createChatSSE } from '../api'

interface Message { role: string; content: string; sources?: any[] }

const store = useAppStore()
const messages = ref<Message[]>([])
const inputText = ref('')
const sending = ref(false)
const errorMsg = ref('')
const msgList = ref<HTMLElement>()

onMounted(async () => {
  if (!store.sessionId) {
    try {
      const session = await api.createSession()
      store.setSessionId(session.id)
    } catch (e) {
      errorMsg.value = '创建会话失败: ' + String(e)
    }
  }
})

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || sending.value || !store.sessionId) return
  inputText.value = ''
  sending.value = true
  errorMsg.value = ''

  messages.value.push({ role: 'user', content: text })
  let assistantContent = ''

  try {
    await createChatSSE(store.sessionId, text, (event, data) => {
      switch (event) {
        case 'thinking':
          messages.value.push({ role: 'system', content: data.message || '思考中...' })
          break
        case 'token':
          assistantContent += data.text
          const last = messages.value[messages.value.length - 1]
          if (last && last.role === 'assistant') {
            last.content = assistantContent
          } else {
            messages.value.push({ role: 'assistant', content: assistantContent })
          }
          break
        case 'source': {
          for (let i = messages.value.length - 1; i >= 0; i--) {
            if (messages.value[i].role === 'assistant') {
              messages.value[i].sources = data.sources
              break
            }
          }
          break
        }
        case 'tool_call':
          messages.value.push({ role: 'system', content: '🔧 ' + data.tool })
          break
        case 'tool_result':
          messages.value.push({ role: 'system', content: '✅ ' + (data.result || '完成') })
          break
      }
      nextTick(() => {
        if (msgList.value) msgList.value.scrollTop = msgList.value.scrollHeight
      })
    })
  } catch (e) {
    errorMsg.value = '发送失败: ' + String(e)
  }
  sending.value = false
  store.triggerTaskRefresh()
}
</script>

<style scoped>
.chat-view { max-width: 800px; margin: 0 auto; height: 100%; display: flex; flex-direction: column; }
.messages { flex: 1; overflow-y: auto; padding: 20px 24px; min-height: 0; }
.empty-hint { text-align: center; color: #aaa; margin-top: 120px; font-size: 15px; }

.msg-row { margin-bottom: 14px; }
.msg-row.user { display: flex; justify-content: flex-end; }
.msg-row.assistant { display: flex; justify-content: flex-start; }
.msg-system { text-align: center; font-size: 12px; color: #888; margin: 6px 0; }

.msg-bubble { max-width: 72%; padding: 10px 14px; border-radius: 10px; font-size: 14px; line-height: 1.6; }
.msg-bubble.user { background: #e6f7ff; color: #333; border-bottom-right-radius: 3px; }
.msg-bubble.assistant { background: #fff; color: #333; border: 1px solid #eee; border-bottom-left-radius: 3px; }
.msg-text { white-space: pre-wrap; word-break: break-word; }
.msg-sources { margin-top: 6px; font-size: 11px; color: #aaa; }
.msg-error { text-align: center; color: #e74c3c; font-size: 13px; margin: 12px 0; }

.input-area { padding: 12px 24px 20px; display: flex; gap: 8px; background: #fff; border-top: 1px solid #eee; }
.chat-input { flex: 1; padding: 10px 14px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px; outline: none; }
.chat-input:focus { border-color: #1890ff; }
.send-btn { padding: 10px 20px; background: #1890ff; color: #fff; border: none; border-radius: 8px; font-size: 14px; cursor: pointer; }
.send-btn:disabled { opacity: .6; cursor: not-allowed; }
.send-btn:not(:disabled):hover { background: #1677cc; }
</style>
