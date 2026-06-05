<template>
  <div class="wrap">
    <div class="card glass login-card">
      <div class="title neon-title">注册狱警账号</div>
      <el-form :model="form" label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="密码（≥6位）">
          <el-input v-model="form.password" type="password" />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input v-model="form.confirm" type="password" />
        </el-form-item>
        <el-button type="primary" style="width: 100%" :loading="loading" @click="submit">注册</el-button>
        <div class="row">
          <el-link type="info" @click="$router.push('/login')">返回登录</el-link>
        </div>
        <el-alert v-if="msg" :title="msg" :type="ok ? 'success' : 'error'" show-icon style="margin-top: 12px" />
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { http } from '../api/http'

const form = reactive({ username: '', password: '', confirm: '' })
const loading = ref(false)
const msg = ref('')
const ok = ref(false)

async function submit() {
  msg.value = ''
  ok.value = false
  loading.value = true
  try {
    const { data } = await http.post('/api/auth/register', {
      username: form.username,
      password: form.password,
      confirm_password: form.confirm,
    })
    ok.value = !!data.ok
    msg.value = data.msg || (data.ok ? '成功' : '失败')
  } catch (e: any) {
    msg.value = e?.response?.data?.msg || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.wrap {
  min-height: 100%;
  display: grid;
  place-items: center;
  padding: 24px;
}
.login-card {
  width: min(520px, 92vw);
  padding: 18px;
}
.title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 12px;
}
.row {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
</style>
