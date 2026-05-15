import { createRouter, createWebHashHistory } from 'vue-router'
import ChatView from '../views/ChatView.vue'
import TaskView from '../views/TaskView.vue'
import KnowledgeView from '../views/KnowledgeView.vue'

const routes = [
  { path: '/', name: 'chat', component: ChatView },
  { path: '/tasks', name: 'tasks', component: TaskView },
  { path: '/knowledge', name: 'knowledge', component: KnowledgeView },
]

export default createRouter({
  history: createWebHashHistory(),
  routes,
})
