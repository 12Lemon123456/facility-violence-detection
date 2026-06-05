<template>
  <div class="panel glass">
    <div class="toolbar">
      <div class="h">系统日志（审计追溯）</div>
      <el-button v-if="isAdmin" type="primary" @click="openForm()">新增</el-button>
      <el-button v-else type="primary" plain :disabled="!canSubmit" @click="openForm()">申请新增</el-button>
    </div>
    <el-table :data="rows" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="created_at" label="时间" width="180" />
      <el-table-column prop="username" label="用户" width="120" />
      <el-table-column prop="role" label="角色" width="100" />
      <el-table-column label="Action" width="180">
        <template #default="{ row }">{{ formatAuditAction(row.action) }}</template>
      </el-table-column>
      <el-table-column label="Details" min-width="280" show-overflow-tooltip>
        <template #default="{ row }">{{ formatAuditDetail(row.action, row.detail) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button size="small" :disabled="!isAdmin && !canSubmit" @click="openForm(row)">
            {{ isAdmin ? '编辑' : '申请修改' }}
          </el-button>
          <el-button size="small" type="danger" plain :disabled="!isAdmin && !canSubmit" @click="remove(row)">
            {{ isAdmin ? '删除' : '申请删除' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dlg" :title="dlgTitle" class="sp-dialog" align-center destroy-on-close>
      <el-form label-width="90px">
        <el-form-item label="用户"><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="角色"><el-input v-model="form.role" /></el-form-item>
        <el-form-item label="动作"><el-input v-model="form.action" /></el-form-item>
        <el-form-item label="详情"><el-input v-model="form.detail" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" @click="save">{{ isAdmin ? '保存' : '提交申请' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { useManage } from '../composables/useManage'
import { useDataRefresh } from '../composables/useDataRefresh'
import { useGuardApply } from '../composables/useGuardApply'
import { formatAuditAction, formatAuditDetail } from '../utils/logText'

const auth = useAuthStore()
const { isAdmin, submitChangeRequest, notifyDataChange } = useManage()
const { canSubmit, refreshSubmitStatus, ensureCanSubmit } = useGuardApply()
const rows = ref<any[]>([])
const dlg = ref(false)
const editing = ref<any>(null)
const form = reactive({ username: '', role: 'guard', action: '', detail: '' })

const dlgTitle = computed(() => (isAdmin.value ? (editing.value ? '编辑日志' : '新增日志') : '申请变更日志'))

async function load() {
  await refreshSubmitStatus()
  const { data } = await http.get('/api/audit', { params: { limit: 300 } })
  rows.value = data.audit || []
}

async function openForm(row?: any) {
  if (!isAdmin.value) {
    try {
      await ensureCanSubmit()
    } catch {
      return
    }
  }
  editing.value = row || null
  form.username = row?.username || auth.username || ''
  form.role = row?.role || auth.role || 'guard'
  form.action = row?.action || ''
  form.detail = row?.detail || ''
  dlg.value = true
}

async function save() {
  const payload: Record<string, unknown> = {
    username: form.username,
    role: form.role,
    action: form.action,
    action_name: form.action,
    detail: form.detail,
  }
  if (editing.value) payload.id = editing.value.id
  try {
    if (isAdmin.value) {
      if (editing.value) {
        await http.put(`/api/audit/${editing.value.id}`, payload)
      } else {
        await http.post('/api/audit', payload)
      }
      ElMessage.success('已保存')
      notifyDataChange()
    } else {
      await submitChangeRequest('audit', editing.value ? 'update' : 'create', payload, '系统日志')
    }
    dlg.value = false
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.error || '操作失败')
  }
}

async function remove(row: any) {
  if (!isAdmin.value) {
    try {
      await ensureCanSubmit()
    } catch {
      return
    }
  }
  await ElMessageBox.confirm('确认删除该日志？', '提示', { type: 'warning' })
  try {
    if (isAdmin.value) {
      await http.delete(`/api/audit/${row.id}`)
      ElMessage.success('已删除')
      notifyDataChange()
    } else {
      await submitChangeRequest('audit', 'delete', { id: row.id }, '系统日志')
    }
    await load()
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error(e?.response?.data?.error || '操作失败')
  }
}

useDataRefresh(load)
</script>

<style scoped>
.panel {
  padding: 12px;
}
.toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}
.h {
  font-weight: 800;
  flex: 1;
}
</style>
