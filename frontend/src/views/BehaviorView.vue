<template>
  <div class="grid">
    <el-row :gutter="12">
      <el-col :span="10">
        <div class="panel glass">
          <div class="h">AI 行为识别（说明）</div>
          <p class="p">
            本系统采用滑动窗口 + 连续帧超阈值计数的状态机触发预警；支持上传视频离线分析，并自动保存关键帧截图作为证据链。
          </p>
          <el-divider />
          <div class="kv"><span class="k">窗口</span><span class="v">32 帧</span></div>
          <div class="kv"><span class="k">步长</span><span class="v">16 帧</span></div>
          <div class="kv"><span class="k">输入尺寸</span><span class="v">224</span></div>
        </div>
      </el-col>
      <el-col :span="14">
        <div class="panel glass">
          <div class="h">行为维度分布（演示）</div>
          <v-chart class="chart" :option="barOpt" autoresize />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const barOpt = computed(() => ({
  backgroundColor: 'transparent',
  textStyle: { color: '#cbd5e1' },
  tooltip: { trigger: 'axis' },
  grid: { left: 40, right: 20, top: 30, bottom: 30 },
  xAxis: {
    type: 'category',
    data: ['正常', '疑似', '聚集', '推搡', '倒地'],
    axisLine: { lineStyle: { color: 'rgba(148,163,184,0.35)' } },
  },
  yAxis: {
    type: 'value',
    splitLine: { lineStyle: { color: 'rgba(148,163,184,0.15)' } },
  },
  series: [
    {
      type: 'bar',
      data: [82, 14, 9, 6, 3],
      itemStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: '#38bdf8' },
            { offset: 1, color: 'rgba(56,189,248,0.15)' },
          ],
        },
      },
    },
  ],
}))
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
  line-height: 1.8;
}
.kv {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px dashed rgba(148, 163, 184, 0.18);
  color: #cbd5e1;
}
.k {
  color: #94a3b8;
}
.chart {
  height: 320px;
  width: 100%;
}
</style>
