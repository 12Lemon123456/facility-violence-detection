import { watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useSyncStore } from '../stores/sync'

/** 监听全局同步版本，管理员/狱警数据变更后自动重新加载列表。 */
export function useDataRefresh(load: () => void | Promise<void>) {
  const { version } = storeToRefs(useSyncStore())
  watch(version, () => void load(), { immediate: true })
}
