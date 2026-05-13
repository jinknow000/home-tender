<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px">
    <n-h3>知识库管理</n-h3>
    <n-upload
      :action="'/api/knowledge/upload'"
      accept=".pdf,.docx,.txt,.md"
      :max-size="10 * 1024 * 1024"
      @finish="handleUploadFinish"
    >
      <n-button>上传文档</n-button>
    </n-upload>
    <n-text depth="3" style="display: block; margin-top: 4px">支持 PDF、Word、Markdown、TXT，最大 10MB</n-text>

    <n-data-table
      :columns="columns"
      :data="documents"
      :loading="loading"
      style="margin-top: 24px"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, h } from 'vue'
import { NButton, useMessage } from 'naive-ui'
import { api } from '../api'

const message = useMessage()
const documents = ref<any[]>([])
const loading = ref(false)

const columns = [
  { title: '文件名', key: 'name' },
  { title: '分块数', key: 'chunk_count', width: 80 },
  {
    title: '操作',
    key: 'actions',
    width: 80,
    render(row: any) {
      return h(NButton, { size: 'small', type: 'error', onClick: () => handleDelete(row.id) }, '删除')
    },
  },
]

async function loadDocuments() {
  loading.value = true
  try {
    documents.value = await api.listDocuments()
  } finally {
    loading.value = false
  }
}

function handleUploadFinish() {
  message.success('上传成功')
  loadDocuments()
}

async function handleDelete(id: string) {
  await api.deleteDocument(id)
  message.success('已删除')
  loadDocuments()
}

onMounted(loadDocuments)
</script>
