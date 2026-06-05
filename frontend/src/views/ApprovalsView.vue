<template>
  <div class="panel glass">
    <div class="head">
      <div class="h">审批中心</div>
      <el-badge :value="pendingCount" :hidden="pendingCount === 0" type="danger">
        <el-tag type="warning">待处理</el-tag>
      </el-badge>
    </div>
    <el-tabs v-model="tab">
      <el-tab-pane label="待审批" name="pending" />
      <el-tab-pane label="已处理" name="done" />
    </el-tabs>
    <el-table :data="filtered" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="requester_username" label="申请人" width="120" />
      <el-table-column prop="resource_label" label="模块" width="130" />
      <el-table-column prop="action" label="操作" width="90">
        <template #default="{ row }">
          <el-tag size="small">{{ actionLabel(row.action) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Change summary" min-width="280" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="summary-text">{{
            formatChangePayload(row.resource_type, row.action, row.payload_json)
          }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="申请时间" width="180" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <template v-if="row.status === 'pending'">
            <el-button type="success" size="small" @click="approve(row)">通过</el-button>
            <el-button type="danger" size="small" plain @click="reject(row)">驳回</el-button>
          </template>
          <span v-else class="muted">{{ row.review_comment || '-' }}</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { http } from '../api/http'
import { useSyncStore } from '../stores/sync'
import { formatChangePayload } from '../utils/logText'

const tab = ref('pending')
const rows = ref<any[]>([])
const pendingCount = ref(0)

const filtered = computed(() => {
  if (tab.value === 'pending') return rows.value.filter((r) => r.status === 'pending')
  return rows.value.filter((r) => r.status !== 'pending')
})

function actionLabel(a: string) {
  return { create: '新增', update: '修改', delete: '删除' }[a] || a
}
function statusLabel(s: string) {
  return { pending: '待审批', approved: '已通过', rejected: '已驳回', failed: '执行失败' }[s] || s
}
function statusType(s: string) {
  if (s === 'pending') return 'warning'
  if (s === 'approved') return 'success'
  if (s === 'rejected') return 'danger'
  return 'info'
}

async function load() {
  const { data } = await http.get('/api/change-requests', { params: { limit: 300 } })
  rows.value = data.requests || []
  const c = await http.get('/api/change-requests/pending-count')
  pendingCount.value = c.data.count || 0
}

async function approve(row: any) {
  const { value } = await ElMessageBox.prompt('审批意见（可选）', '通过申请', {
    confirmButtonText: '通过',
    cancelButtonText: '取消',
  }).catch(() => ({ value: null }))
  if (value === null) return
  await http.post(`/api/change-requests/${row.id}/approve`, { comment: value || '已通过' })
  ElMessage.success('已通过并执行')
  useSyncStore().notifyChange()
  await load()
}

async function reject(row: any) {
  const { value } = await ElMessageBox.prompt('驳回原因', '驳回申请', {
    confirmButtonText: '驳回',
    cancelButtonText: '取消',
    inputValue: '不符合规范',
  }).catch(() => ({ value: null }))
  if (value === null) return
  await http.post(`/api/change-requests/${row.id}/reject`, { comment: value })
  ElMessage.success('已驳回')
  useSyncStore().notifyChange()
  await load()
}

watch(tab, load)
onMounted(load)

defineExpose({ refresh: load, pendingCount })
</script>

<style scoped>
.panel {
  padding: 12px;
}
.head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}
.h {
  font-weight: 800;
}
.summary-text {
  color: #cbd5e1;
  font-size: 13px;
  line-height: 1.6;
}
.muted {
  color: #64748b;
  font-size: 12px;
}
</style>
