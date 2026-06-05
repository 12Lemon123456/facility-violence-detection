import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useSyncStore } from '../stores/sync'

import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import MainLayout from '../layouts/MainLayout.vue'

import DashboardView from '../views/DashboardView.vue'
import MonitorView from '../views/MonitorView.vue'
import BehaviorView from '../views/BehaviorView.vue'
import AlertsView from '../views/AlertsView.vue'
import PermissionsView from '../views/PermissionsView.vue'
import AuditView from '../views/AuditView.vue'
import StatsView from '../views/StatsView.vue'
import ModelView from '../views/ModelView.vue'
import SettingsView from '../views/SettingsView.vue'
import ApprovalsView from '../views/ApprovalsView.vue'
import MyRequestsView from '../views/MyRequestsView.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/register', component: RegisterView, meta: { public: true } },
    {
      path: '/',
      component: MainLayout,
      children: [
        { path: '', redirect: '/dashboard' },
        { path: 'dashboard', component: DashboardView },
        { path: 'monitor', component: MonitorView },
        { path: 'behavior', component: BehaviorView },
        { path: 'alerts', component: AlertsView },
        { path: 'permissions', component: PermissionsView, meta: { adminOnly: true } },
        { path: 'audit', component: AuditView, meta: { adminOnly: true } },
        { path: 'stats', component: StatsView, meta: { adminOnly: true } },
        { path: 'model', component: ModelView, meta: { adminOnly: true } },
        { path: 'settings', component: SettingsView, meta: { adminOnly: true } },
        { path: 'approvals', component: ApprovalsView, meta: { adminOnly: true } },
        { path: 'my-requests', component: MyRequestsView },
      ],
    },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.public) return true
  if (!auth.isAuthed()) return '/login'
  if (to.meta.adminOnly && auth.role !== 'admin') return '/dashboard'
  return true
})

router.afterEach((to) => {
  if (to.meta.public) return
  void useSyncStore().pollIfChanged()
})
