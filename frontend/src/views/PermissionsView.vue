<template>
  <div class="panel glass">
    <div class="toolbar">
      <div class="h">权限管理（用户）</div>
      <template v-if="isAdmin">
        <el-button type="primary" @click="openForm()">新增用户</el-button>
      </template>
      <el-button v-else type="primary" plain :disabled="!canSubmit" @click="openForm()">申请新增用户</el-button>
    </div>
    <p v-if="!isAdmin" class="hint">狱警账号新增/修改用户需提交申请，由管理员在「审批中心」通过后生效。</p>
    <el-table :data="rows" stripe class="user-table">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="用户名" min-width="120" />
      <el-table-column prop="role" label="角色" width="100">
        <template #default="{ row }">
          {{ row.role === 'admin' ? '管理员' : '狱警' }}
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" min-width="160" show-overflow-tooltip />
      <el-table-column label="操作" :width="isAdmin ? 180 : 200" fixed="right">
        <template #default="{ row }">
          <el-button
            size="small"
            :disabled="(row.username === 'admin' && !isAdmin) || (!isAdmin && !canSubmit)"
            @click="openForm(row)"
          >
            {{ isAdmin ? '编辑' : '申请修改' }}
          </el-button>
          <el-button
            size="small"
            type="danger"
            plain
            :disabled="row.username === 'admin' || (!isAdmin && !canSubmit)"
            @click="remove(row)"
          >
            {{ isAdmin ? '删除' : '申请删除' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="dlg"
      :title="dlgTitle"
      class="sp-dialog"
      align-center
      destroy-on-close
      :close-on-click-modal="false"
      @closed="onDialogClosed"
    >
      <el-form label-position="top" class="user-form">
        <el-form-item label="用户名" required>
          <el-input v-model="form.username" :disabled="!!editing" placeholder="登录用户名" clearable />
        </el-form-item>
        <el-form-item :label="isAdmin && editing ? '新密码（可选）' : '密码'" :required="!editing">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            :placeholder="editing ? '留空表示不修改' : '至少 6 位'"
            clearable
          />
        </el-form-item>
        <el-form-item label="角色" required>
          <el-select v-model="form.role" placeholder="选择角色" style="width: 100%">
            <el-option v-if="isAdmin" label="管理员" value="admin" />
            <el-option label="狱警" value="guard" />
          </el-select>
        </el-form-item>
        <el-alert
          v-if="!isAdmin"
          type="info"
          :closable="false"
          show-icon
          title="提交后将进入待审批状态，管理员通过后方可写入系统。"
        />
      </el-form>
      <template #footer>
        <div class="dlg-footer">
          <el-button @click="dlg = false">取消</el-button>
          <el-button type="primary" @click="save">{{ submitLabel }}</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { http } from '../api/http'
import { useManage } from '../composables/useManage'
import { useDataRefresh } from '../composables/useDataRefresh'
import { useGuardApply } from '../composables/useGuardApply'

const { isAdmin, submitChangeRequest, notifyDataChange } = useManage()
const { canSubmit, refreshSubmitStatus, ensureCanSubmit } = useGuardApply()
const rows = ref<any[]>([])
const dlg = ref(false)
const editing = ref<any>(null)
const form = reactive({ username: '', password: '', role: 'guard' })

const dlgTitle = computed(() => {
  if (isAdmin.value) {
    return editing.value ? '编辑用户' : '新增用户'
  }
  return editing.value ? '申请修改用户' : '申请新增用户'
})

const submitLabel = computed(() => {
  if (isAdmin.value) return '保存'
  return editing.value ? '提交修改申请' : '提交新增申请'
})

async function load() {
  await refreshSubmitStatus()
  const { data } = await http.get('/api/users')
  rows.value = data.users || []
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
  form.username = row?.username || ''
  form.password = ''
  form.role = row?.role === 'admin' && !isAdmin.value ? 'guard' : row?.role || 'guard'
  dlg.value = true
}

function onDialogClosed() {
  editing.value = null
  form.username = ''
  form.password = ''
  form.role = 'guard'
}

async function save() {
  const username = form.username.trim()
  if (!username) {
    ElMessage.warning('请填写用户名')
    return
  }
  if (!editing.value && !form.password) {
    ElMessage.warning('请填写密码')
    return
  }
  if (!editing.value && form.password.length < 6) {
    ElMessage.warning('密码至少 6 位')
    return
  }

  const payload: Record<string, unknown> = {
    username,
    role: isAdmin.value ? form.role : 'guard',
  }
  if (form.password) payload.password = form.password
  if (editing.value) payload.id = editing.value.id

  try {
    if (isAdmin.value) {
      if (editing.value) {
        await http.put(`/api/users/${editing.value.id}`, payload)
      } else {
        await http.post('/api/users', payload)
      }
      ElMessage.success('已保存')
      notifyDataChange()
    } else {
      await submitChangeRequest(
        'user',
        editing.value ? 'update' : 'create',
        payload,
        editing.value ? '权限管理-修改用户' : '权限管理-新增用户',
      )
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
  await ElMessageBox.confirm(`删除用户 ${row.username}？`, '提示', { type: 'warning' })
  try {
    if (isAdmin.value) {
      await http.delete(`/api/users/${row.id}`)
      ElMessage.success('已删除')
      notifyDataChange()
    } else {
      await submitChangeRequest('user', 'delete', { id: row.id }, '权限管理-删除用户')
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
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}
.h {
  font-weight: 800;
  flex: 1;
  min-width: 120px;
}
.hint {
  margin: 0 0 12px;
  color: #94a3b8;
  font-size: 13px;
  line-height: 1.6;
}
.user-table {
  width: 100%;
}
.user-form {
  width: 100%;
}
.dlg-footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}
</style>
