<template>
  <div class="grid">
    <el-row :gutter="12">
      <el-col :span="24">
        <div class="panel glass">
          <div class="h">离线视频分析</div>
          <p class="p">上传 mp4/avi/mov/mkv，后端将运行模型与预警状态机，并写入报警记录。</p>
          <el-upload
            drag
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".mp4,.avi,.mov,.mkv"
            @change="onPick"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽文件到此处，或点击选择</div>
          </el-upload>
          <el-button type="primary" style="margin-top: 12px" :loading="loading" :disabled="!file" @click="run">
            开始分析
          </el-button>
          <el-input
            v-model="videoPath"
            style="margin-top: 12px"
            placeholder="或填写包内相对路径（相对 smart_prison），例如 uploads/demo.mp4"
          />
          <el-button style="margin-top: 8px" :loading="loading" @click="runPath">按路径分析</el-button>
          <el-alert
            v-if="msg"
            :title="msg"
            :type="msgOk ? 'success' : 'error'"
            show-icon
            style="margin-top: 12px"
          />
          <div v-if="resultExplain.length" class="explain">
            <div class="explain-title">分析结果说明</div>
            <p v-for="(line, i) in resultExplain" :key="i">{{ line }}</p>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { http, TIMEOUT_ANALYZE_MS } from '../api/http'
import { useSyncStore } from '../stores/sync'
import { buildVideoAnalysisSummary } from '../utils/logText'

const file = ref<File | null>(null)
const videoPath = ref('')
const loading = ref(false)
const msg = ref('')
const msgOk = ref(true)
const resultExplain = ref<string[]>([])

function onPick(uploadFile: UploadFile) {
  file.value = (uploadFile.raw as File) || null
}

function showAnalyzeResult(data: Record<string, unknown>) {
  resultExplain.value = buildVideoAnalysisSummary(data)
  const stats = (data.stats || {}) as Record<string, unknown>
  const n = Number(stats.alert_count ?? (data.alerts as unknown[] | undefined)?.length ?? 0)
  const modelOk = stats.model_loaded === true
  if (data.error) {
    msgOk.value = false
    msg.value = String(data.error)
    return
  }
  if (!modelOk) {
    msgOk.value = false
    msg.value = '分析结束，但模型未加载，未产生有效预警。请联系管理员检查模型文件。'
    return
  }
  msgOk.value = true
  msg.value = `分析完成：已写入 ${n} 条报警记录。`
  ElMessage.success(msg.value)
  useSyncStore().notifyChange()
}

async function run() {
  msg.value = ''
  msgOk.value = true
  resultExplain.value = []
  if (!file.value) return
  loading.value = true
  try {
    const fd = new FormData()
    fd.append('video', file.value)
    const { data } = await http.post('/api/analyze', fd, { timeout: TIMEOUT_ANALYZE_MS })
    showAnalyzeResult(data as Record<string, unknown>)
  } catch (e: any) {
    resultExplain.value = []
    msgOk.value = false
    msg.value = formatAnalyzeError(e)
    ElMessage.error(msg.value)
  } finally {
    loading.value = false
  }
}

async function runPath() {
  msg.value = ''
  msgOk.value = true
  resultExplain.value = []
  if (!videoPath.value.trim()) return
  loading.value = true
  try {
    const fd = new FormData()
    fd.append('video_path', videoPath.value.trim())
    const { data } = await http.post('/api/analyze', fd, { timeout: TIMEOUT_ANALYZE_MS })
    showAnalyzeResult(data as Record<string, unknown>)
  } catch (e: any) {
    resultExplain.value = []
    msgOk.value = false
    msg.value = formatAnalyzeError(e)
    ElMessage.error(msg.value)
  } finally {
    loading.value = false
  }
}

function formatAnalyzeError(e: any): string {
  const m = String(e?.message || '')
  const status = e?.response?.status
  if (status === 401) {
    return '登录已失效，请重新登录后再分析视频。'
  }
  if (status === 502 || status === 503 || m.includes('502') || m.includes('503')) {
    return '无法连接后端服务（502）。请确认已执行 ./start.sh 且端口与 runtime_port.json 一致。'
  }
  if (e?.code === 'ECONNABORTED' || m.includes('timeout')) {
    return '请求超时：视频分析在 CPU 上可能较慢，已延长前端等待时间；若仍超时请换更短视频或换带 GPU 的机器。'
  }
  return e?.response?.data?.error || m || '视频分析失败，请稍后重试或联系管理员。'
}
</script>

<style scoped>
.grid {
  padding: 4px;
}
.panel {
  padding: 12px;
}
.h {
  font-weight: 800;
  margin-bottom: 10px;
}
.p {
  color: #94a3b8;
  line-height: 1.7;
}
.explain {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 10px;
  border: 1px solid rgba(56, 189, 248, 0.25);
  background: rgba(56, 189, 248, 0.06);
}
.explain-title {
  font-weight: 700;
  color: #7dd3fc;
  margin-bottom: 8px;
  font-size: 14px;
}
.explain p {
  margin: 0 0 8px;
  color: #94a3b8;
  font-size: 13px;
  line-height: 1.75;
}
.explain p:last-child {
  margin-bottom: 0;
}
</style>
