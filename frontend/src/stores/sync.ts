import { defineStore } from 'pinia'
import { ref } from 'vue'
import { http } from '../api/http'

export type SummaryStats = {
  alerts: number
  prisoners: number
  users: number
  audit: number
}

/** 全局数据同步：管理员与狱警共用同一 SQLite，前端通过版本号触发各页刷新。 */
export const useSyncStore = defineStore('sync', () => {
  const version = ref(0)
  const summary = ref<SummaryStats>({ alerts: 0, prisoners: 0, users: 0, audit: 0 })

  async function refreshSummary() {
    const { data } = await http.get('/api/stats/summary')
    summary.value = data
    return data
  }

  /** 任意写操作后调用，各业务页 watch version 并重新拉取列表。 */
  function notifyChange() {
    version.value += 1
    void refreshSummary()
  }

  /** 定时轮询：仅当统计数字变化时通知各页刷新（多账号/多终端同步）。 */
  async function pollIfChanged() {
    const prev = JSON.stringify(summary.value)
    await refreshSummary()
    if (JSON.stringify(summary.value) !== prev) {
      version.value += 1
    }
  }

  return { version, summary, refreshSummary, notifyChange, pollIfChanged }
})
