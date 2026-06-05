<template>
  <div class="panel glass">
    <div class="toolbar">
      <div class="h">报警记录（证据链）</div>
      <el-button v-if="isAdmin" type="primary" @click="openForm()">新增</el-button>
      <el-button v-else type="primary" plain :disabled="!canSubmit" @click="openForm()">申请新增</el-button>
    </div>
    <el-table :data="rows" stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="alert_time" label="时间" width="180" />
      <el-table-column prop="video_path" label="视频" min-width="180" show-overflow-tooltip />
      <el-table-column prop="frame_idx" label="帧" width="80" />
      <el-table-column prop="prob" label="概率" width="90" />
      <el-table-column label="服刑人员" min-width="160">
        <template #default="{ row }">
          <span>{{ formatPrisonerCell(row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="截图" width="120">
        <template #default="{ row }">
          <el-image
            v-if="imgUrl(row.snapshot_path)"
            :src="imgUrl(row.snapshot_path)"
            :preview-src-list="[imgUrl(row.snapshot_path)]"
            style="width: 90px; height: 52px; border-radius: 8px"
            fit="cover"
          />
        </template>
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
      <el-form label-width="100px">
        <el-form-item label="报警时间"><el-input v-model="form.alert_time" /></el-form-item>
        <el-form-item label="视频路径"><el-input v-model="form.video_path" /></el-form-item>
        <el-form-item label="帧号"><el-input-number v-model="form.frame_idx" :min="0" /></el-form-item>
        <el-form-item label="概率"><el-input-number v-model="form.prob" :min="0" :max="1" :step="0.01" /></el-form-item>
        <el-form-item label="截图路径"><el-input v-model="form.snapshot_path" /></el-form-item>
        <el-form-item label="服刑人员">
          <el-select
            v-model="form.prisoner_id"
            clearable
            filterable
            placeholder="选择服刑人员（库表 ID）"
            style="width: 100%"
          >
            <el-option
              v-for="p in prisonerOptions"
              :key="p.id"
              :label="`ID ${p.id} · ${p.prisoner_code} ${p.name}`"
              :value="p.id"
            />
          </el-select>
          <el-text type="info" size="small" style="display: block; margin-top: 6px">
            列表显示「ID 数字」；须选择系统中已存在的服刑人员主键 ID，审批通过后写入报警记录。
          </el-text>
        </el-form-item>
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
import { useManage } from '../composables/useManage'
import { useDataRefresh } from '../composables/useDataRefresh'
import { useGuardApply } from '../composables/useGuardApply'

const { isAdmin, submitChangeRequest, notifyDataChange } = useManage()
const { canSubmit, refreshSubmitStatus, ensureCanSubmit } = useGuardApply()
const rows = ref<any[]>([])
const prisonerOptions = ref<{ id: number; prisoner_code: string; name: string }[]>([])
const dlg = ref(false)
const editing = ref<any>(null)
const form = reactive({
  alert_time: '',
  video_path: '',
  frame_idx: 0,
  prob: 0.8,
  snapshot_path: '',
  prisoner_id: undefined as number | undefined,
})

const dlgTitle = computed(() => {
  const pre = editing.value ? '编辑' : '新增'
  return isAdmin.value ? pre + '报警' : '申请' + pre + '报警'
})

function basename(p?: string) {
  if (!p) return ''
  return String(p).replaceAll('\\', '/').split('/').pop() || ''
}
function imgUrl(p?: string) {
  const n = basename(p)
  return n ? `/api/uploads/demo_alert/${encodeURIComponent(n)}` : ''
}

function formatPrisonerCell(row: {
  prisoner_id?: number | null
  prisoner_name?: string
  prisoner_code?: string
}) {
  if (row.prisoner_id == null) return '—'
  const idPart = `ID ${row.prisoner_id}`
  const namePart = row.prisoner_name || row.prisoner_code
  return namePart ? `${idPart}（${namePart}）` : idPart
}

async function loadPrisoners() {
  try {
    const { data } = await http.get('/api/prisoners')
    prisonerOptions.value = (data.prisoners || []).map((p: any) => ({
      id: p.id,
      prisoner_code: p.prisoner_code,
      name: p.name,
    }))
  } catch {
    prisonerOptions.value = []
  }
}

async function load() {
  await refreshSubmitStatus()
  await loadPrisoners()
  const { data } = await http.get('/api/alerts', { params: { limit: 200 } })
  rows.value = data.alerts || []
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
  if (row) {
    form.alert_time = row.alert_time
    form.video_path = row.video_path || ''
    form.frame_idx = row.frame_idx ?? 0
    form.prob = row.prob ?? 0
    form.snapshot_path = row.snapshot_path || ''
    form.prisoner_id = row.prisoner_id ?? undefined
  } else {
    form.alert_time = new Date().toISOString().slice(0, 19).replace('T', ' ')
    form.video_path = ''
    form.frame_idx = 0
    form.prob = 0.8
    form.snapshot_path = ''
    form.prisoner_id = undefined
  }
  dlg.value = true
}

async function save() {
  const payload: Record<string, unknown> = {
    alert_time: form.alert_time,
    video_path: form.video_path,
    frame_idx: form.frame_idx,
    prob: form.prob,
    snapshot_path: form.snapshot_path,
    prisoner_id: form.prisoner_id ?? null,
  }
  if (editing.value) payload.id = editing.value.id
  try {
    if (isAdmin.value) {
      if (editing.value) {
        await http.put(`/api/alerts/${editing.value.id}`, payload)
      } else {
        await http.post('/api/alerts', payload)
      }
      ElMessage.success('已保存')
      notifyDataChange()
    } else {
      await submitChangeRequest(
        'alert',
        editing.value ? 'update' : 'create',
        payload,
        '报警记录',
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
  await ElMessageBox.confirm('确认删除该报警记录？', '提示', { type: 'warning' })
  try {
    if (isAdmin.value) {
      await http.delete(`/api/alerts/${row.id}`)
      ElMessage.success('已删除')
      notifyDataChange()
    } else {
      await submitChangeRequest('alert', 'delete', { id: row.id }, '报警记录')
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
