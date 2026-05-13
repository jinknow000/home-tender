<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px">
    <n-h3>家庭事务</n-h3>
    <n-radio-group :value="statusFilter" @update:value="setFilter" style="margin-bottom: 16px">
      <n-radio-button value="">全部</n-radio-button>
      <n-radio-button value="pending">待处理</n-radio-button>
      <n-radio-button value="in_progress">处理中</n-radio-button>
      <n-radio-button value="done">已完成</n-radio-button>
    </n-radio-group>

    <n-spin :show="loading">
      <div v-if="tasks.length === 0" style="text-align: center; padding: 60px; color: #999">
        暂无事务
      </div>
      <n-card v-for="task in tasks" :key="task.id" style="margin-bottom: 12px" size="small">
        <template #header>
          <n-space align="center">
            <n-tag :type="statusType(task.status)" size="small">{{ statusLabel(task.status) }}</n-tag>
            <n-text strong>{{ task.ht_id }}</n-text>
          </n-space>
        </template>
        <n-text strong>{{ task.title }}</n-text>
        <n-text v-if="task.description" depth="2" style="display: block; margin-top: 4px">{{ task.description }}</n-text>
        <n-text v-if="task.note" style="display: block; margin-top: 4px; color: #666">备注: {{ task.note }}</n-text>
        <template #action>
          <n-space>
            <n-button v-if="task.status === 'pending'" size="small" @click="updateStatus(task.id, 'in_progress')">标记处理中</n-button>
            <n-button v-if="task.status === 'in_progress'" size="small" type="primary" @click="updateStatus(task.id, 'done')">标记已完成</n-button>
            <n-button size="small" @click="showNoteInput(task)">备注</n-button>
          </n-space>
        </template>
      </n-card>
    </n-spin>

    <n-modal v-model:show="noteModalVisible" title="补充备注">
      <n-card style="width: 400px">
        <n-input v-model:value="noteText" type="textarea" placeholder="输入备注..." />
        <n-button type="primary" style="margin-top: 12px" @click="saveNote">保存</n-button>
      </n-card>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useMessage } from 'naive-ui'
import { api } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const messageUi = useMessage()
const tasks = ref<any[]>([])
const loading = ref(false)
const statusFilter = ref('')
const noteModalVisible = ref(false)
const noteText = ref('')
const currentTaskId = ref('')

function statusType(status: string) {
  return status === 'done' ? 'success' : status === 'in_progress' ? 'warning' : 'default' as const
}

function statusLabel(status: string) {
  return status === 'pending' ? '待处理' : status === 'in_progress' ? '处理中' : '已完成'
}

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await api.listTasks(statusFilter.value || undefined)
  } finally {
    loading.value = false
  }
}

function setFilter(val: string) {
  statusFilter.value = val
  loadTasks()
}

async function updateStatus(id: string, status: string) {
  await api.updateTaskStatus(id, status)
  messageUi.success('状态已更新')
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
  messageUi.success('备注已保存')
  loadTasks()
}

onMounted(loadTasks)
watch(() => store.refreshTasksTrigger, loadTasks)
</script>
