<template>
  <div class="task-view">
    <h2>家庭事务</h2>
    <div class="filters">
      <button :class="['filter-btn', { active: statusFilter === '' }]" @click="setFilter('')">全部</button>
      <button :class="['filter-btn', { active: statusFilter === 'pending' }]" @click="setFilter('pending')">待处理</button>
      <button :class="['filter-btn', { active: statusFilter === 'in_progress' }]" @click="setFilter('in_progress')">处理中</button>
      <button :class="['filter-btn', { active: statusFilter === 'done' }]" @click="setFilter('done')">已完成</button>
    </div>

    <div v-if="errorMsg" class="error-box">{{ errorMsg }}</div>
    <div v-if="loading" class="loading">加载中...</div>

    <div v-if="!loading && !errorMsg && tasks.length === 0" class="empty">暂无事务</div>

    <div v-for="task in tasks" :key="task.id" class="task-card">
      <div class="task-header">
        <span :class="['status-tag', task.status]">{{ statusLabel(task.status) }}</span>
        <span class="task-id">{{ task.ht_id }}</span>
      </div>
      <div class="task-title">{{ task.title }}</div>
      <div v-if="task.description" class="task-desc">{{ task.description }}</div>
      <div v-if="task.note" class="task-note">备注: {{ task.note }}</div>
      <div class="task-actions">
        <button v-if="task.status === 'pending'" class="btn-sm primary" @click="updateStatus(task.id, 'in_progress')">标记处理中</button>
        <button v-if="task.status === 'in_progress'" class="btn-sm success" @click="updateStatus(task.id, 'done')">标记已完成</button>
        <button class="btn-sm" @click="showNoteInput(task)">备注</button>
      </div>
    </div>

    <div v-if="noteModalVisible" class="modal-overlay" @click.self="noteModalVisible = false">
      <div class="modal-box">
        <h3>补充备注</h3>
        <textarea v-model="noteText" class="note-textarea" placeholder="输入备注..."></textarea>
        <div class="modal-actions">
          <button class="btn-sm" @click="noteModalVisible = false">取消</button>
          <button class="btn-sm primary" @click="saveNote">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { api } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const tasks = ref<any[]>([])
const loading = ref(false)
const statusFilter = ref('')
const errorMsg = ref('')
const noteModalVisible = ref(false)
const noteText = ref('')
const currentTaskId = ref('')

function statusLabel(s: string) {
  return s === 'pending' ? '待处理' : s === 'in_progress' ? '处理中' : '已完成'
}

async function loadTasks() {
  loading.value = true; errorMsg.value = ''
  try {
    tasks.value = await api.listTasks(statusFilter.value || undefined)
  } catch (e) {
    errorMsg.value = '加载失败: ' + String(e)
  } finally {
    loading.value = false
  }
}

function setFilter(v: string) { statusFilter.value = v; loadTasks() }

async function updateStatus(id: string, status: string) {
  await api.updateTaskStatus(id, status)
  store.triggerTaskRefresh()
  loadTasks()
}

function showNoteInput(task: any) {
  currentTaskId.value = task.id
  noteText.value = task.note || ''
  noteModalVisible.value = true
}

async function saveNote() {
  await api.addTaskNote(currentTaskId.value, noteText.value)
  noteModalVisible.value = false
  loadTasks()
}

onMounted(loadTasks)
watch(() => store.refreshTasksTrigger, loadTasks)
</script>

<style scoped>
.task-view { max-width: 800px; margin: 0 auto; padding: 24px; }
h2 { font-size: 20px; font-weight: 600; margin-bottom: 16px; }
.filters { display: flex; gap: 8px; margin-bottom: 20px; }
.filter-btn { padding: 6px 16px; border: 1px solid #ddd; border-radius: 6px; background: #fff; cursor: pointer; font-size: 13px; }
.filter-btn.active { background: #1890ff; color: #fff; border-color: #1890ff; }
.error-box { background: #fff2f0; border: 1px solid #ffccc7; color: #e74c3c; padding: 10px 14px; border-radius: 6px; margin-bottom: 12px; font-size: 13px; }
.loading { text-align: center; color: #999; padding: 40px; }
.empty { text-align: center; color: #999; padding: 60px; }

.task-card { background: #fff; border: 1px solid #eee; border-radius: 8px; padding: 16px; margin-bottom: 12px; }
.task-header { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.status-tag { padding: 2px 8px; border-radius: 4px; font-size: 12px; }
.status-tag.pending { background: #f5f5f5; color: #999; }
.status-tag.in_progress { background: #fff7e6; color: #fa8c16; }
.status-tag.done { background: #f6ffed; color: #52c41a; }
.task-id { font-size: 13px; color: #999; font-family: monospace; }
.task-title { font-size: 15px; font-weight: 500; }
.task-desc { font-size: 13px; color: #666; margin-top: 4px; }
.task-note { font-size: 13px; color: #888; margin-top: 4px; }
.task-actions { margin-top: 10px; display: flex; gap: 8px; }
.btn-sm { padding: 4px 12px; border: 1px solid #ddd; border-radius: 4px; background: #fff; cursor: pointer; font-size: 12px; }
.btn-sm.primary { background: #1890ff; color: #fff; border-color: #1890ff; }
.btn-sm.success { background: #52c41a; color: #fff; border-color: #52c41a; }

.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,.4); display: flex; align-items: center; justify-content: center; z-index: 100; }
.modal-box { background: #fff; border-radius: 10px; padding: 24px; width: 400px; }
.modal-box h3 { margin-bottom: 12px; }
.note-textarea { width: 100%; height: 80px; border: 1px solid #ddd; border-radius: 6px; padding: 8px; font-size: 13px; resize: vertical; }
.modal-actions { margin-top: 12px; display: flex; justify-content: flex-end; gap: 8px; }
</style>
