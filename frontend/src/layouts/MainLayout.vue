<template>
  <el-container class="shell">
    <el-aside width="240px" class="aside glass">
      <div class="brand">
        <div class="neon-title">智慧监狱</div>
        <div class="sub">智能视频分析</div>
      </div>
      <el-menu
        :default-active="active"
        class="menu"
        background-color="transparent"
        text-color="#cbd5e1"
        active-text-color="#38bdf8"
        router
      >
        <el-menu-item index="/dashboard">总览大屏</el-menu-item>
        <el-menu-item index="/monitor">视频分析</el-menu-item>
        <el-menu-item index="/behavior">AI 行为识别</el-menu-item>
        <el-menu-item index="/alerts">报警记录</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/permissions">权限管理</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/audit">系统日志</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/stats">数据统计</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/model">模型状态</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/settings">系统设置</el-menu-item>
        <el-menu-item v-if="isAdmin" index="/approvals">
          <span>审批中心</span>
          <el-badge v-if="pendingCount > 0" :value="pendingCount" class="menu-badge" />
        </el-menu-item>
        <el-menu-item v-if="!isAdmin" index="/my-requests">我的申请</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header height="56px" class="top glass">
        <div class="top-left">
          <span class="pill">ONLINE</span>
          <span class="muted">指挥调度 · 行为分析 · 证据链</span>
        </div>
        <div class="top-right">
          <el-badge v-if="isAdmin && pendingCount > 0" :value="pendingCount" class="hdr-badge">
            <el-button size="small" type="warning" @click="router.push('/approvals')">待审批</el-button>
          </el-badge>
          <span class="user">{{ auth.username }}（{{ roleLabel }}）</span>
          <el-button size="small" type="primary" plain @click="onLogout">退出</el-button>
        </div>
      </el-header>
      <el-main class="main">
        <el-alert
          v-if="!isAdmin && !guardCanSubmit"
          type="warning"
          :closable="false"
          show-icon
          class="guard-pending-banner"
          :title="guardBlockMessage"
          @click="router.push('/my-requests')"
        />
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { useSyncStore } from '../stores/sync'
import { useGuardApply } from '../composables/useGuardApply'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const pendingCount = ref(0)
let pollTimer: ReturnType<typeof setInterval> | undefined
let syncTimer: ReturnType<typeof setInterval> | undefined
const syncStore = useSyncStore()

const isAdmin = computed(() => auth.role === 'admin')
const { canSubmit: guardCanSubmit, blockMessage: guardBlockMessage, refreshSubmitStatus } =
  useGuardApply()

const active = computed(() => (route.path.startsWith('/') ? route.path : `/${route.path}`))

async function refreshPending() {
  if (!isAdmin.value) return
  try {
    const { data } = await http.get('/api/change-requests/pending-count')
    pendingCount.value = data.count || 0
  } catch {
    pendingCount.value = 0
  }
}

const roleLabel = computed(() => {
  if (auth.role === 'admin') return '管理员'
  if (auth.role === 'guard') return '狱警'
  return auth.role || '-'
})

async function onLogout() {
  await auth.logout()
  router.push('/login')
}

onMounted(() => {
  void syncStore.refreshSummary()
  refreshPending()
  void refreshSubmitStatus()
  pollTimer = setInterval(() => {
    refreshPending()
    void refreshSubmitStatus()
  }, 15000)
  syncTimer = setInterval(() => void syncStore.pollIfChanged(), 10000)
})
onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
  if (syncTimer) clearInterval(syncTimer)
})
</script>

<style scoped>
.shell {
  height: 100%;
}
.aside {
  margin: 12px;
  padding: 12px 8px;
}
.brand {
  padding: 10px 12px 14px;
  border-bottom: 1px solid rgba(56, 189, 248, 0.18);
  margin-bottom: 8px;
}
.brand .sub {
  color: #94a3b8;
  font-size: 12px;
  margin-top: 6px;
}
.menu {
  border-right: none;
}
.top {
  margin: 12px 12px 0 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
}
.pill {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 999px;
  border: 1px solid rgba(52, 211, 153, 0.35);
  color: #34d399;
  font-size: 12px;
  margin-right: 10px;
}
.muted {
  color: #94a3b8;
  font-size: 13px;
}
.user {
  color: #cbd5e1;
  margin-right: 10px;
  font-size: 13px;
}
.main {
  padding: 12px 12px 18px 0;
}
.menu-badge {
  margin-left: 8px;
}
.hdr-badge {
  margin-right: 12px;
}
.guard-pending-banner {
  margin: 0 0 10px;
  cursor: pointer;
}
</style>
