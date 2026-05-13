<template>
  <n-config-provider :locale="zhCN">
    <n-layout style="height: 100vh">
      <n-layout-header bordered style="padding: 0 24px; height: 56px; display: flex; align-items: center">
        <n-space align="center">
          <n-text strong style="font-size: 18px">HomeTender</n-text>
          <n-text depth="3">AI 家庭事务管家</n-text>
        </n-space>
        <n-menu
          mode="horizontal"
          :value="currentRoute"
          :options="menuOptions"
          style="margin-left: 40px"
          @update:value="(val: string) => $router.push(val)"
        />
      </n-layout-header>
      <n-layout-content>
        <router-view />
      </n-layout-content>
    </n-layout>
  </n-config-provider>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { zhCN } from 'naive-ui'

const router = useRouter()
const currentRoute = computed(() => router.currentRoute.value.path)

const menuOptions = [
  { label: '对话', key: '/' },
  { label: '事务面板', key: '/tasks' },
  { label: '知识库', key: '/knowledge' },
]
</script>
