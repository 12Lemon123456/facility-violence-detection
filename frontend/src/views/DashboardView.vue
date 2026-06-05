<template>
  <div class="grid">
    <el-row :gutter="12">
      <el-col :span="6" v-for="c in cards" :key="c.k">
        <div class="kpi glass">
          <div class="k">{{ c.k }}</div>
          <div class="v neon-title">{{ c.v }}</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="12" style="margin-top: 12px">
      <el-col :span="14">
        <div class="panel glass">
          <div class="h">近 7 日预警趋势（演示）</div>
          <v-chart class="chart" :option="lineOpt" autoresize />
        </div>
      </el-col>
      <el-col :span="10">
        <div class="panel glass">
          <div class="h">风险画像（演示）</div>
          <v-chart class="chart" :option="radarOpt" autoresize />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useSyncStore } from '../stores/sync'

const sync = useSyncStore()
const { summary } = storeToRefs(sync)

const cards = computed(() => [
  { k: '预警事件', v: String(summary.value.alerts) },
  { k: '服刑人员', v: String(summary.value.prisoners) },
  { k: '系统用户', v: String(summary.value.users) },
  { k: '审计记录', v: String(summary.value.audit) },
])

watch(
  () => sync.version,
  () => {
    void sync.refreshSummary()
  },
  { immediate: true },
)

const lineOpt = computed(() => ({
  backgroundColor: 'transparent',
  textStyle: { color: '#cbd5e1' },
  tooltip: { trigger: 'axis' },
  grid: { left: 40, right: 20, top: 30, bottom: 30 },
  xAxis: {
    type: 'category',
    data: ['D-6', 'D-5', 'D-4', 'D-3', 'D-2', 'D-1', '今天'],
    axisLine: { lineStyle: { color: 'rgba(148,163,184,0.35)' } },
  },
  yAxis: {
    type: 'value',
    axisLine: { show: false },
    splitLine: { lineStyle: { color: 'rgba(148,163,184,0.15)' } },
  },
  series: [
    {
      type: 'line',
      smooth: true,
      data: [2, 3, 2, 6, 4, 5, Math.max(1, Math.min(12, summary.value.alerts % 12))],
      lineStyle: { width: 3, color: '#38bdf8' },
      areaStyle: { color: 'rgba(56,189,248,0.12)' },
    },
  ],
}))

const radarOpt = computed(() => ({
  backgroundColor: 'transparent',
  textStyle: { color: '#cbd5e1' },
  radar: {
    indicator: [
      { name: '聚集', max: 10 },
      { name: '奔跑', max: 10 },
      { name: '推搡', max: 10 },
      { name: '倒地', max: 10 },
      { name: '越界', max: 10 },
    ],
    splitLine: { lineStyle: { color: 'rgba(148,163,184,0.18)' } },
    splitArea: { show: false },
    axisLine: { lineStyle: { color: 'rgba(148,163,184,0.25)' } },
  },
  series: [
    {
      type: 'radar',
      data: [{ value: [6, 4, 7, 3, 5], name: '综合', areaStyle: { color: 'rgba(56,189,248,0.15)' } }],
      lineStyle: { color: '#38bdf8' },
    },
  ],
}))

</script>

<style scoped>
.grid {
  padding: 4px;
}
.kpi {
  padding: 14px 14px 12px;
}
.k {
  color: #94a3b8;
  font-size: 12px;
}
.v {
  margin-top: 8px;
  font-size: 28px;
  font-weight: 800;
}
.panel {
  padding: 12px;
}
.h {
  color: #e2e8f0;
  font-weight: 700;
  margin-bottom: 8px;
}
.chart {
  height: 320px;
  width: 100%;
}
</style>
