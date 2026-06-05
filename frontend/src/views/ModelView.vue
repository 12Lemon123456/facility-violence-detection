<template>
  <div class="panel glass">
    <div class="h">模型状态</div>
    <el-descriptions :column="1" border>
      <el-descriptions-item label="权重文件">{{ info.loaded_path }}</el-descriptions-item>
      <el-descriptions-item label="是否存在">
        <el-tag :type="info.exists ? 'success' : 'danger'">{{ info.exists ? '是' : '否' }}</el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="大小（字节）">{{ info.size_bytes }}</el-descriptions-item>
    </el-descriptions>
    <p class="p">
      若不存在：请将训练好的 <code>violence_cnnpool_best.pt</code> 放到 <code>models/</code> 目录后重启。
    </p>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive } from 'vue'
import { http } from '../api/http'

const info = reactive<any>({ loaded_path: '', exists: false, size_bytes: 0 })

onMounted(async () => {
  const { data } = await http.get('/api/model/status')
  Object.assign(info, data)
})
</script>

<style scoped>
.panel {
  padding: 12px;
}
.h {
  font-weight: 800;
  margin-bottom: 10px;
}
.p {
  margin-top: 12px;
  color: #94a3b8;
  line-height: 1.8;
}
code {
  color: #bae6fd;
}
</style>
