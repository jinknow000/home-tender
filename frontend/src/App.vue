<template>
  <div class="app">
    <header class="header">
      <span class="logo">HomeTender</span>
      <span class="subtitle">AI 家庭事务管家</span>
      <nav class="nav">
        <router-link to="/" class="nav-link" active-class="active" exact>对话</router-link>
        <router-link to="/tasks" class="nav-link" active-class="active">事务面板</router-link>
        <router-link to="/knowledge" class="nav-link" active-class="active">知识库</router-link>
      </nav>
    </header>
    <main class="content">
      <router-view v-slot="{ Component }">
        <keep-alive>
          <component :is="Component" />
        </keep-alive>
      </router-view>
    </main>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
const router = useRouter()
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }

.app { height: 100vh; display: flex; flex-direction: column; }

.header {
  height: 56px; padding: 0 24px; display: flex; align-items: center;
  border-bottom: 1px solid #e8e8e8; flex-shrink: 0; background: #fff;
}
.logo { font-size: 18px; font-weight: 700; color: #1a1a1a; }
.subtitle { font-size: 13px; color: #999; margin-left: 8px; }
.nav { margin-left: 40px; display: flex; gap: 4px; }
.nav-link {
  padding: 6px 16px; border-radius: 6px; text-decoration: none;
  color: #555; font-size: 14px; transition: all .2s;
}
.nav-link:hover { background: #f5f5f5; color: #333; }
.nav-link.active { background: #e6f7ff; color: #1890ff; font-weight: 600; }

.content { flex: 1; overflow-y: auto; background: #fafafa; }
</style>
