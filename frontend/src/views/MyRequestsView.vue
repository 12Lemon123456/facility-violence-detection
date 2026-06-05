<template>
  <div class="panel glass">
    <div class="toolbar">
      <div class="h">我的变更申请</div>
      <el-button type="primary" :disabled="!canSubmit" @click="openApply">提交新申请</el-button>
    </div>

    <el-alert
      v-if="!canSubmit && pendingRequest"
      type="warning"
      :closable="false"
      show-icon
      class="block-alert"
      :title="blockMessage"
    >
      <p class="pending-line">申请编号 #{{ pendingRequest.id }} · {{ pendingRequest.resource_label }}</p>
      <p class="pending-line">{{ pendingSummaryText }}</p>
      <p class="pending-line">管理员在「审批中心」通过或驳回后，您才能继续提交新申请或进行其他写操作。</p>
    </el-alert>

    <p v-else class="p">狱警修改数据须在此提交申请；管理员审批通过后才会写入系统。</p>

    <el-table :data="rows" stripe>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="resource_label" label="模块" width="130" />
      <el-table-column prop="action" label="操作" width="90">
        <template #default="{ row }">{{ actionLabel(row.action) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="review_comment" label="审批意见" min-width="140" show-overflow-tooltip />
      <el-table-column prop="created_at" label="申请时间" width="180" />
      <el-table-column label="申请内容" min-width="280" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="summary-text">{{
            formatChangePayload(row.resource_type, row.action, row.payload_json)
          }}</span>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="dlg"
      title="提交新申请"
      class="sp-dialog"
      align-center
      destroy-on-close
      :close-on-click-modal="false"
      @open="onDialogOpen"
    >
      <el-form label-position="top" class="apply-form">
        <el-form-item label="申请模块" required>
          <el-select v-model="form.resource_type" style="width: 100%" @change="onResourceChange">
            <el-option label="报警记录" value="alert" />
            <el-option label="系统日志" value="audit" />
            <el-option label="服刑人员（统计）" value="prisoner" />
          </el-select>
        </el-form-item>
        <el-form-item label="操作类型" required>
          <el-select v-model="form.action" style="width: 100%">
            <el-option label="新增" value="create" />
            <el-option label="修改" value="update" />
            <el-option label="删除" value="delete" />
          </el-select>
        </el-form-item>

        <template v-if="form.resource_type === 'alert'">
          <el-form-item v-if="form.action !== 'create'" label="报警记录 ID" required>
            <el-input-number v-model="form.id" :min="1" style="width: 100%" />
          </el-form-item>
          <template v-if="form.action === 'create' || form.action === 'update'">
            <el-form-item label="报警时间"><el-input v-model="form.alert_time" placeholder="2026-05-21 14:00:00" /></el-form-item>
            <el-form-item label="视频路径"><el-input v-model="form.video_path" placeholder="uploads/xxx.mp4" /></el-form-item>
            <el-form-item label="帧号"><el-input-number v-model="form.frame_idx" :min="0" style="width: 100%" /></el-form-item>
            <el-form-item label="概率"><el-input-number v-model="form.prob" :min="0" :max="1" :step="0.01" style="width: 100%" /></el-form-item>
          </template>
        </template>

        <template v-if="form.resource_type === 'audit'">
          <el-form-item v-if="form.action !== 'create'" label="日志 ID" required>
            <el-input-number v-model="form.id" :min="1" style="width: 100%" />
          </el-form-item>
          <template v-if="form.action === 'create' || form.action === 'update'">
            <el-form-item label="动作名称"><el-input v-model="form.audit_action" /></el-form-item>
            <el-form-item label="详情说明"><el-input v-model="form.detail" type="textarea" /></el-form-item>
          </template>
        </template>

        <template v-if="form.resource_type === 'prisoner'">
          <el-form-item v-if="form.action !== 'create'" label="服刑人员 ID" required>
            <el-input-number v-model="form.id" :min="1" style="width: 100%" />
          </el-form-item>
          <template v-if="form.action === 'create' || form.action === 'update'">
            <el-form-item label="编号"><el-input v-model="form.prisoner_code" :disabled="form.action === 'update'" /></el-form-item>
            <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
            <el-form-item label="性别">
              <el-select v-model="form.gender" placeholder="请选择性别" style="width: 100%">
                <el-option v-for="g in genderOptions" :key="g" :label="g" :value="g" />
              </el-select>
            </el-form-item>
            <el-form-item label="监区">
              <el-select
                v-model="form.unit"
                placeholder="请选择监区"
                filterable
                allow-create
                default-first-option
                style="width: 100%"
              >
                <el-option v-for="u in unitOptions" :key="u" :label="u" :value="u" />
              </el-select>
            </el-form-item>
            <el-form-item label="风险等级"><el-input-number v-model="form.risk_level" :min="1" :max="10" style="width: 100%" /></el-form-item>
          </template>
        </template>

        <el-alert type="info" :closable="false" show-icon title="提交后状态为「待审批」，管理员处理前不可再提交其他申请。" />
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitApply">提交申请</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { http } from '../api/http'
import { useDataRefresh } from '../composables/useDataRefresh'
import { useGuardApply } from '../composables/useGuardApply'
import { useSyncStore } from '../stores/sync'
import { formatChangePayload } from '../utils/logText'
import type { ManageAction, ResourceType } from '../composables/useManage'

const genderOptions = ['男', '女']
const defaultUnits = ['第一监区', '第二监区', '第三监区', '第四监区']
const unitOptions = ref<string[]>([...defaultUnits])

const rows = ref<any[]>([])
const dlg = ref(false)
const submitting = ref(false)

const {
  canSubmit,
  pendingRequest,
  blockMessage,
  refreshSubmitStatus,
  ensureCanSubmit,
  pendingSummary,
} = useGuardApply()

const pendingSummaryText = computed(() => pendingSummary())

const RESOURCE_LABELS: Record<string, string> = {
  alert: '报警记录',
  audit: '系统日志',
  prisoner: '服刑人员统计',
}

const form = reactive({
  resource_type: 'alert' as ResourceType,
  action: 'create' as ManageAction,
  id: undefined as number | undefined,
  alert_time: '',
  video_path: '',
  frame_idx: 0,
  prob: 0.8,
  audit_action: '',
  detail: '',
  prisoner_code: '',
  name: '',
  gender: '',
  unit: '',
  risk_level: 3,
})

function statusLabel(s: string) {
  return { pending: '待审批', approved: '已通过', rejected: '已驳回', failed: '执行失败' }[s] || s
}
function statusType(s: string) {
  if (s === 'pending') return 'warning'
  if (s === 'approved') return 'success'
  if (s === 'rejected') return 'danger'
  return 'info'
}
function actionLabel(a: string) {
  return { create: '新增', update: '修改', delete: '删除' }[a] || a
}

function resetForm() {
  form.resource_type = 'alert'
  form.action = 'create'
  form.id = undefined
  form.alert_time = new Date().toISOString().slice(0, 19).replace('T', ' ')
  form.video_path = ''
  form.frame_idx = 0
  form.prob = 0.8
  form.audit_action = ''
  form.detail = ''
  form.prisoner_code = ''
  form.name = ''
  form.gender = '男'
  form.unit = defaultUnits[0]
  form.risk_level = 3
}

function onResourceChange() {
  form.action = 'create'
  form.id = undefined
}

function buildPayload(): Record<string, unknown> {
  const rt = form.resource_type
  const act = form.action
  if (act !== 'create' && form.id) return { id: form.id }

  if (rt === 'alert') {
    return {
      id: form.id,
      alert_time: form.alert_time,
      video_path: form.video_path,
      frame_idx: form.frame_idx,
      prob: form.prob,
    }
  }
  if (rt === 'audit') {
    return {
      id: form.id,
      action: form.audit_action,
      action_name: form.audit_action,
      detail: form.detail,
    }
  }
  return {
    id: form.id,
    prisoner_code: form.prisoner_code,
    name: form.name,
    gender: form.gender,
    unit: form.unit,
    risk_level: form.risk_level,
  }
}

function validate(): boolean {
  if (form.action !== 'create' && !form.id) {
    ElMessage.warning('请填写记录 ID')
    return false
  }
  if (form.resource_type === 'prisoner' && form.action === 'create') {
    if (!form.prisoner_code.trim() || !form.name.trim()) {
      ElMessage.warning('请填写编号与姓名')
      return false
    }
  }
  return true
}

async function loadUnitOptions() {
  try {
    const { data } = await http.get('/api/unit-options')
    const fromDb = (data.units || []) as string[]
    unitOptions.value = [...new Set([...defaultUnits, ...fromDb])].sort()
  } catch {
    unitOptions.value = [...defaultUnits]
  }
}

async function load() {
  await refreshSubmitStatus()
  await loadUnitOptions()
  const { data } = await http.get('/api/change-requests')
  rows.value = data.requests || []
}

async function openApply() {
  try {
    await ensureCanSubmit()
    resetForm()
    dlg.value = true
  } catch {
    /* blocked */
  }
}

function onDialogOpen() {
  if (!canSubmit.value) {
    dlg.value = false
  }
}

async function submitApply() {
  if (!validate()) return
  submitting.value = true
  try {
    await ensureCanSubmit()
    const payload = buildPayload()
    if (form.action !== 'create' && form.id) payload.id = form.id

    const { data } = await http.post('/api/change-requests', {
      resource_type: form.resource_type,
      action: form.action,
      payload,
      resource_label: RESOURCE_LABELS[form.resource_type],
    })
    ElMessage.success(data.msg || '已提交，请等待管理员审批')
    dlg.value = false
    useSyncStore().notifyChange()
    await load()
  } catch (e: any) {
    const msg = e?.response?.data?.error || e?.message
    if (msg && msg !== 'pending_block') ElMessage.error(msg)
  } finally {
    submitting.value = false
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
  margin-bottom: 12px;
}
.h {
  font-weight: 800;
  flex: 1;
}
.p {
  color: #94a3b8;
  margin: 0 0 12px;
  line-height: 1.6;
}
.block-alert {
  margin-bottom: 14px;
}
.pending-line {
  margin: 4px 0 0;
  color: #cbd5e1;
  font-size: 13px;
  line-height: 1.6;
}
.summary-text {
  color: #cbd5e1;
  font-size: 13px;
}
.apply-form {
  width: 100%;
}
</style>
