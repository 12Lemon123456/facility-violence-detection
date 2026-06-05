/** Turn stored audit / request detail strings into readable English (no JSON shown in UI). */

function parseLooseObject(raw: string | null | undefined): Record<string, unknown> | null {
  if (!raw || typeof raw !== 'string') return null
  const s = raw.trim()
  if (!s.startsWith('{') && !s.startsWith('[')) return null
  try {
    return JSON.parse(s.replace(/'/g, '"')) as Record<string, unknown>
  } catch {
    return null
  }
}

const ACTION_LABELS: Record<string, string> = {
  login: 'User sign-in',
  logout: 'User sign-out',
  config_update: 'System settings updated',
  video_analyze: 'Offline video analysis',
  video_mapping_set: 'Video–prisoner mapping updated',
  prisoner_create: 'Inmate record created',
  prisoner_update: 'Inmate record updated',
  prisoner_delete: 'Inmate record deleted',
  alert_create: 'Alert record created',
  alert_update: 'Alert record updated',
  alert_delete: 'Alert record deleted',
  user_create: 'User account created',
  user_update: 'User account updated',
  user_delete: 'User account deleted',
  change_request_submit: 'Change request submitted',
  change_request_approve: 'Change request approved',
  change_request_reject: 'Change request rejected',
}

export function formatAuditAction(action: string | null | undefined): string {
  if (!action) return '—'
  return ACTION_LABELS[action] || action.replace(/_/g, ' ')
}

export function formatAuditDetail(action: string | null | undefined, detail: string | null | undefined): string {
  if (!detail) return '—'
  const d = detail.trim()
  if (!d.startsWith('{')) {
    if (d === 'api token login') return 'Signed in with API token.'
    return d
  }

  const obj = parseLooseObject(d)
  if (!obj) return 'Record updated.'

  const act = action || ''

  if (act === 'video_analyze' || obj.video_key != null) {
    const key = String(obj.video_key ?? 'unknown video')
    const n = obj.alert_count != null ? Number(obj.alert_count) : null
    if (n != null) {
      return `Analyzed video "${key}". ${n} alert(s) were generated and saved.`
    }
    return `Analyzed video "${key}".`
  }

  if (act === 'config_update' || (obj.threshold != null || obj.consecutive != null)) {
    const parts: string[] = []
    if (obj.threshold != null) parts.push(`threshold set to ${obj.threshold}`)
    if (obj.consecutive != null) parts.push(`consecutive count set to ${obj.consecutive}`)
    return parts.length ? `Settings updated: ${parts.join('; ')}.` : 'System settings updated.'
  }

  if (act.startsWith('change_request') || obj.request_id != null) {
    const rid = obj.request_id != null ? `request #${obj.request_id}` : 'change request'
    const res = obj.resource != null ? ` on ${obj.resource}` : ''
    const op = obj.action != null ? ` (${obj.action})` : ''
    return `Processed ${rid}${res}${op}.`
  }

  if (obj.username != null) {
    return `User account: ${obj.username}.`
  }

  if (obj.id != null && act.includes('delete')) {
    return `Deleted record ID ${obj.id}.`
  }

  if (obj.id != null && act.includes('update')) {
    return `Updated record ID ${obj.id}.`
  }

  if (obj.id != null) {
    return `Record ID ${obj.id}.`
  }

  if (obj.prisoner_code != null) {
    return `Inmate ${obj.prisoner_code}${obj.name ? ` (${obj.name})` : ''}.`
  }

  if (obj.video_key != null) {
    return `Video file: ${obj.video_key}.`
  }

  return 'Operation completed.'
}

export function formatChangeAction(action: string): string {
  const map: Record<string, string> = {
    create: 'Create',
    update: 'Update',
    delete: 'Delete',
  }
  return map[action] || action
}

export function formatChangePayload(
  resourceType: string,
  action: string,
  payloadJson: string | null | undefined,
): string {
  const obj = parseLooseObject(payloadJson || '') || {}
  const act = formatChangeAction(action)

  if (resourceType === 'alert') {
    if (action === 'delete') return `${act} alert record ID ${obj.id ?? '—'}.`
    if (action === 'create') {
      return `${act} alert at ${obj.alert_time ?? '—'} for video ${obj.video_path ?? '—'}.`
    }
    const pid =
      obj.prisoner_id != null && obj.prisoner_id !== ''
        ? `, inmate ID ${obj.prisoner_id}`
        : ''
    return `${act} alert record ID ${obj.id ?? '—'}${pid}.`
  }

  if (resourceType === 'user') {
    if (action === 'delete') return `${act} user ID ${obj.id ?? '—'}.`
    if (action === 'create') return `${act} user "${obj.username ?? '—'}" with role ${obj.role ?? 'guard'}.`
    return `${act} user ID ${obj.id ?? '—'}${obj.username ? ` (${obj.username})` : ''}.`
  }

  if (resourceType === 'audit') {
    if (action === 'delete') return `${act} audit log ID ${obj.id ?? '—'}.`
    return `${act} audit entry: ${obj.action ?? obj.action_name ?? 'event'}.`
  }

  if (resourceType === 'prisoner') {
    if (action === 'delete') return `${act} inmate ID ${obj.id ?? '—'}.`
    if (action === 'create') {
      return `${act} inmate ${obj.prisoner_code ?? '—'}, name ${obj.name ?? '—'}.`
    }
    return `${act} inmate ID ${obj.id ?? '—'}.`
  }

  return `${act} ${resourceType} record.`
}

/** 视频分析结果说明（狱警/答辩用中文展示） */
export function buildVideoAnalysisSummary(data: Record<string, unknown>): string[] {
  const lines: string[] = []
  const stats = (data.stats || {}) as Record<string, unknown>
  const alerts = (data.alerts || []) as Array<Record<string, unknown>>
  const count = Number(stats.alert_count ?? alerts.length ?? 0)
  const total = Number(stats.total_frames ?? 0)
  const maxProb = stats.max_prob != null ? Number(stats.max_prob) : null
  const modelOk = stats.model_loaded === true

  lines.push(
    `共处理 ${total || '—'} 帧。模型${modelOk ? '已成功加载' : '未加载（请检查 models/violence_cnnpool_best.pt）'}。`,
  )
  if (maxProb != null) {
    lines.push(`全程最高异常行为概率：${(maxProb * 100).toFixed(2)}%（数值越高越接近暴力/异常）。`)
  }
  lines.push(`按「系统设置」中的阈值 T 与连续次数 K 判定，本次共写入 ${count} 条报警记录。`)
  if (count === 0) {
    lines.push('未触发报警：可更换视频，或由管理员适当降低阈值 T。')
  } else {
    alerts.forEach((a, i) => {
      const prob = a.prob != null ? `${(Number(a.prob) * 100).toFixed(2)}%` : '—'
      lines.push(
        `报警 ${i + 1}：第 ${a.frame_idx ?? '—'} 帧，时间 ${a.time ?? '—'}，概率 ${prob}。` +
          (a.snapshot_path ? ' 已保存截图，可在「报警记录」中查看。' : ' 未保存截图。'),
      )
    })
  }
  return lines
}
