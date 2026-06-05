<template>
  <div class="grid">
    <div class="panel glass">
      <div class="h">数据统计</div>
      <v-chart class="chart" :option="opt" autoresize />
    </div>
    <div class="panel glass">
      <div class="toolbar">
        <div class="h">服刑人员（统计维度数据）</div>
        <el-button v-if="isAdmin" type="primary" @click="openForm()">新增</el-button>
        <el-button v-else type="primary" plain :disabled="!canSubmit" @click="openForm()">申请新增</el-button>
      </div>
      <el-table :data="prisoners" stripe>
        <el-table-column prop="prisoner_code" label="编号" width="120" />
        <el-table-column prop="name" label="姓名" width="120" />
        <el-table-column prop="gender" label="性别" width="80" />
        <el-table-column prop="unit" label="监区" />
        <el-table-column prop="risk_level" label="风险" width="80" />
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
    </div>

    <el-dialog v-model="dlg" :title="dlgTitle" class="sp-dialog" align-center destroy-on-close>
      <el-form label-width="100px">
        <el-form-item label="编号"><el-input v-model="form.prisoner_code" :disabled="!!editing" /></el-form-item>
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
        <el-form-item label="风险等级"><el-input-number v-model="form.risk_level" :min="1" :max="10" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.remarks" type="textarea" /></el-form-item>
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
import { storeToRefs } from 'pinia'
import { ElMessage, ElMessageBox } from 'element-plus'
import { http } from '../api/http'
import { useManage } from '../composables/useManage'
import { useDataRefresh } from '../composables/useDataRefresh'
import { useGuardApply } from '../composables/useGuardApply'
import { useSyncStore } from '../stores/sync'

const { isAdmin, submitChangeRequest, notifyDataChange } = useManage()
const { canSubmit, refreshSubmitStatus, ensureCanSubmit } = useGuardApply()
const { summary: s } = storeToRefs(useSyncStore())
const genderOptions = ['男', '女']
const defaultUnits = ['第一监区', '第二监区', '第三监区', '第四监区']
const unitOptions = ref<string[]>([...defaultUnits])

const prisoners = ref<any[]>([])
const dlg = ref(false)
const editing = ref<any>(null)
const form = reactive({
  prisoner_code: '',
  name: '',
  gender: '',
  unit: '',
  risk_level: 3,
  remarks: '',
})

const dlgTitle = computed(() =>
  isAdmin.value ? (editing.value ? '编辑服刑人员' : '新增服刑人员') : '申请变更服刑人员',
)

const opt = computed(() => ({
  backgroundColor: 'transparent',
  textStyle: { color: '#cbd5e1' },
  title: { text: '库表记录数', left: 'center', textStyle: { color: '#e2e8f0' } },
  tooltip: { trigger: 'item' },
  series: [
    {
      type: 'pie',
      radius: ['34%', '70%'],
      label: { color: '#cbd5e1' },
      data: [
        { name: '预警', value: s.value.alerts },
        { name: '服刑人员', value: s.value.prisoners },
        { name: '用户', value: s.value.users },
        { name: '审计', value: s.value.audit },
      ],
      itemStyle: { borderColor: 'rgba(15,23,42,0.9)', borderWidth: 2 },
    },
  ],
}))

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
  await useSyncStore().refreshSummary()
  const p = await http.get('/api/prisoners')
  prisoners.value = p.data.prisoners || []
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
    Object.assign(form, {
      prisoner_code: row.prisoner_code,
      name: row.name,
      gender: row.gender || '',
      unit: row.unit || '',
      risk_level: row.risk_level ?? 3,
      remarks: row.remarks || '',
    })
  } else {
    form.prisoner_code = ''
    form.name = ''
    form.gender = '男'
    form.unit = defaultUnits[0]
    form.risk_level = 3
    form.remarks = ''
  }
  dlg.value = true
}

async function save() {
  const payload: Record<string, unknown> = { ...form }
  if (editing.value) payload.id = editing.value.id
  try {
    if (isAdmin.value) {
      if (editing.value) {
        await http.put(`/api/prisoners/${editing.value.id}`, payload)
      } else {
        await http.post('/api/prisoners', payload)
      }
      ElMessage.success('已保存')
      notifyDataChange()
    } else {
      await submitChangeRequest('prisoner', editing.value ? 'update' : 'create', payload, '数据统计-服刑人员')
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
  await ElMessageBox.confirm('确认删除该服刑人员？', '提示', { type: 'warning' })
  try {
    if (isAdmin.value) {
      await http.delete(`/api/prisoners/${row.id}`)
      ElMessage.success('已删除')
      notifyDataChange()
    } else {
      await submitChangeRequest('prisoner', 'delete', { id: row.id }, '数据统计-服刑人员')
    }
    await load()
  } catch (e: any) {
    if (e !== 'cancel') ElMessage.error(e?.response?.data?.error || '操作失败')
  }
}

useDataRefresh(load)
</script>

<style scoped>
.grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 4px;
}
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
.chart {
  height: 360px;
  width: 100%;
}
</style>
