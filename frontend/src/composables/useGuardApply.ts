import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { formatChangePayload } from '../utils/logText'

const canSubmit = ref(true)
const pendingCount = ref(0)
const pendingRequest = ref<Record<string, unknown> | null>(null)
const blockMessage = ref('')

export function useGuardApply() {
  const auth = useAuthStore()
  const isGuard = computed(() => auth.role === 'guard')

  async function refreshSubmitStatus() {
    if (!isGuard.value) {
      canSubmit.value = true
      pendingCount.value = 0
      pendingRequest.value = null
      blockMessage.value = ''
      return
    }
    const { data } = await http.get('/api/change-requests/submit-status')
    canSubmit.value = !!data.can_submit
    pendingCount.value = data.pending_count ?? 0
    pendingRequest.value = data.pending_request ?? null
    blockMessage.value = data.message || ''
  }

  async function ensureCanSubmit() {
    await refreshSubmitStatus()
    if (!canSubmit.value) {
      ElMessage.warning(blockMessage.value || '请等待管理员审批通过后再操作')
      throw new Error('pending_block')
    }
  }

  function pendingSummary(): string {
    const p = pendingRequest.value
    if (!p) return ''
    return formatChangePayload(
      String(p.resource_type || ''),
      String(p.action || ''),
      String(p.payload_json || ''),
    )
  }

  return {
    isGuard,
    canSubmit,
    pendingCount,
    pendingRequest,
    blockMessage,
    refreshSubmitStatus,
    ensureCanSubmit,
    pendingSummary,
  }
}
