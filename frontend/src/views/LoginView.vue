<template>
  <div class="wrap">
    <div class="card glass login-card">
      <div class="title neon-title">智慧监狱 · 登录</div>
      <div class="hint">管理员：admin / admin123，验证码 123456；狱警：test / test123</div>
      <el-form :model="form" label-position="top" @submit.prevent>
        <el-form-item label="用户名">
          <el-input v-model="form.username" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" autocomplete="current-password" />
        </el-form-item>
        <el-form-item label="管理员验证码（管理员必填）">
          <el-input v-model="form.captcha" placeholder="默认 123456" />
        </el-form-item>
        <el-button type="primary" style="width: 100%" :loading="loading" @click="submit">进入系统</el-button>
        <div class="row">
          <el-link type="info" @click="$router.push('/register')">注册狱警账号</el-link>
        </div>
        <el-alert v-if="err" :title="err" type="error" show-icon style="margin-top: 12px" />
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const form = reactive({
  username: '',
  password: '',
  captcha: '',
})
const loading = ref(false)
const err = ref('')

async function submit() {
  err.value = ''
  loading.value = true
  try {
    await auth.login({ username: form.username, password: form.password, captcha: form.captcha })
    router.push('/dashboard')
  } catch (e: any) {
    err.value = e?.message || '登录失败'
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
  padding: 18px 18px 10px;
}
.title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 8px;
}
.hint {
  color: #94a3b8;
  font-size: 12px;
  line-height: 1.5;
  margin-bottom: 12px;
}
.row {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}
</style>
