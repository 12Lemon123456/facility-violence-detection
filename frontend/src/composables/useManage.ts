import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import { http } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { useSyncStore } from '../stores/sync'
import { useGuardApply } from './useGuardApply'

export type ResourceType = 'alert' | 'user' | 'audit' | 'prisoner'
export type ManageAction = 'create' | 'update' | 'delete'

export function useManage() {
  const auth = useAuthStore()
  const isAdmin = computed(() => auth.role === 'admin')

  async function submitChangeRequest(
    resource_type: ResourceType,
    action: ManageAction,
    payload: Record<string, unknown>,
    resource_label?: string,
  ) {
    const guard = useGuardApply()
    await guard.ensureCanSubmit()
    const { data } = await http.post('/api/change-requests', {
      resource_type,
      action,
      payload,
      resource_label,
    })
    ElMessage.success(data.msg || '已提交审批申请，请等待管理员审批')
    useSyncStore().notifyChange()
    await guard.refreshSubmitStatus()
    return data
  }

  function notifyDataChange() {
    useSyncStore().notifyChange()
  }

  return { isAdmin, submitChangeRequest, notifyDataChange }
}
