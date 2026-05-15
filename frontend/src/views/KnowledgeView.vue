<template>
  <div class="knowledge-view">
    <h2>知识库管理</h2>
    <div class="upload-row">
      <input ref="fileInput" type="file" accept=".pdf,.docx,.txt,.md" @change="handleUpload" style="display:none" />
      <button class="upload-btn" @click="($refs.fileInput as HTMLInputElement).click()">上传文档</button>
      <span class="upload-hint">支持 PDF、Word、Markdown、TXT，最大 10MB</span>
    </div>

    <div v-if="errorMsg" class="error-box">{{ errorMsg }}</div>
    <div v-if="uploadMsg" class="success-box">{{ uploadMsg }}</div>

    <div v-if="documents.length === 0 && !errorMsg" class="empty">暂无文档，上传一个开始吧</div>

    <table v-if="documents.length > 0" class="doc-table">
      <thead>
        <tr><th>文件名</th><th style="width:80px">分块数</th><th style="width:80px">操作</th></tr>
      </thead>
      <tbody>
        <tr v-for="doc in documents" :key="doc.id">
          <td>{{ doc.name }}</td>
          <td style="text-align:center">{{ doc.chunk_count }}</td>
          <td style="text-align:center">
            <button class="btn-sm danger" @click="handleDelete(doc.id)">删除</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api'

const documents = ref<any[]>([])
const loading = ref(false)
const errorMsg = ref('')
const uploadMsg = ref('')

async function loadDocuments() {
  loading.value = true; errorMsg.value = ''
  try {
    documents.value = await api.listDocuments()
  } catch (e) {
    errorMsg.value = '加载失败: ' + String(e)
  } finally {
    loading.value = false
  }
}

async function handleUpload(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploadMsg.value = '正在上传: ' + file.name + ' (' + Math.round(file.size/1024) + 'KB)...'
  errorMsg.value = ''
  try {
    const result = await api.uploadDocument(file)
    uploadMsg.value = (result.message || '上传成功') + ' — ' + file.name
    await loadDocuments()
  } catch (err) {
    errorMsg.value = '上传失败 [' + file.name + ']: ' + String(err)
  }
}

async function handleDelete(id: string) {
  errorMsg.value = ''
  try {
    await api.deleteDocument(id)
    uploadMsg.value = '已删除'
    await loadDocuments()
  } catch (e) {
    errorMsg.value = '删除失败: ' + String(e)
  }
}

onMounted(loadDocuments)
</script>

<style scoped>
.knowledge-view { max-width: 800px; margin: 0 auto; padding: 24px; }
h2 { font-size: 20px; font-weight: 600; margin-bottom: 16px; }
.upload-row { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.upload-btn { padding: 8px 18px; background: #1890ff; color: #fff; border-radius: 6px; cursor: pointer; font-size: 14px; }
.upload-btn:hover { background: #1677cc; }
.upload-hint { font-size: 12px; color: #999; }
.error-box { background: #fff2f0; border: 1px solid #ffccc7; color: #e74c3c; padding: 10px 14px; border-radius: 6px; margin-bottom: 12px; font-size: 13px; }
.success-box { background: #f6ffed; border: 1px solid #b7eb8f; color: #52c41a; padding: 10px 14px; border-radius: 6px; margin-bottom: 12px; font-size: 13px; }
.empty { text-align: center; color: #999; padding: 60px; }

.doc-table { width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #eee; border-radius: 8px; overflow: hidden; }
.doc-table th { text-align: left; padding: 10px 14px; background: #fafafa; font-size: 13px; color: #666; border-bottom: 1px solid #eee; }
.doc-table td { padding: 10px 14px; font-size: 14px; border-bottom: 1px solid #f5f5f5; }
.btn-sm { padding: 4px 12px; border: 1px solid #ddd; border-radius: 4px; background: #fff; cursor: pointer; font-size: 12px; }
.btn-sm.danger { color: #e74c3c; border-color: #e74c3c; }
.btn-sm.danger:hover { background: #fff2f0; }
</style>
