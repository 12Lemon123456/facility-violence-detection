<template>
  <div class="panel glass">
    <div class="h">系统设置</div>
    <el-form label-width="140px" style="max-width: 520px">
      <el-form-item label="阈值 T">
        <el-input-number v-model="form.threshold" :min="0" :max="1" :step="0.05" />
      </el-form-item>
      <el-form-item label="连续次数 K">
        <el-input-number v-model="form.consecutive" :min="1" :max="10" :step="1" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :disabled="!isAdmin" @click="save">保存</el-button>
        <el-text v-if="!isAdmin" type="warning" style="margin-left: 10px">仅管理员可修改</el-text>
      </el-form-item>
      <el-alert v-if="msg" :title="msg" :type="ok ? 'success' : 'error'" show-icon />
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { useSyncStore } from '../stores/sync'

const auth = useAuthStore()
const isAdmin = computed(() => auth.role === 'admin')

const form = reactive({ threshold: 0.7, consecutive: 3 })
const msg = ref('')
const ok = ref(false)

onMounted(async () => {
  const { data } = await http.get('/api/config')
  form.threshold = data.threshold
  form.consecutive = data.consecutive
})

async function save() {
  msg.value = ''
  ok.value = false
  try {
    await http.post('/api/config', { threshold: form.threshold, consecutive: form.consecutive })
    ok.value = true
    msg.value = '已保存'
    useSyncStore().notifyChange()
  } catch (e: any) {
    ok.value = false
    msg.value = e?.response?.data?.error || '保存失败'
  }
}
</script>

<style scoped>
.panel {
  padding: 12px;
}
.h {
  font-weight: 800;
  margin-bottom: 10px;
}
</style>
