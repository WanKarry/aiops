<template>
  <div ref="containerRef" class="login-container">
    <div class="scanline"></div>
    <div class="login-card">
      <div class="login-header">
        <h1 class="glitch-text neon-glow-blue">AIOPS</h1>
        <p class="sub-title neon-glow-pink">// 智能运维平台 //</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" class="login-form">
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            placeholder="USERNAME"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="PASSWORD"
            prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            class="cp-btn login-btn"
            size="large"
            :loading="loading"
            @click="handleLogin"
          >
            LOGIN &gt;&gt;
          </el-button>
        </el-form-item>
      </el-form>
      <div class="register-link">
        <span style="color: #666;">NO ACCOUNT?</span>
        <router-link to="/register" class="neon-glow-purple"> REGISTER &gt;&gt;</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login } from '@/api/accounts'
import { useAuthStore } from '@/stores/auth'
import { useFloatingOrbs } from '@/composables/useFloatingOrbs'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref(null)
const containerRef = ref(null)
const loading = ref(false)
useFloatingOrbs(containerRef)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const handleLogin = async () => {
  await formRef.value.validate()
  loading.value = true
  try {
    const res = await login(form)
    authStore.setTokens(res.data.access, res.data.refresh)
    ElMessage.success('登录成功')
    router.push('/')
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0a0616;
  position: relative;
  overflow: hidden;
}

.login-container::after {
  content: '';
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(0, 240, 255, 0.10) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 0, 229, 0.08) 1px, transparent 1px);
  background-size: 40px 40px;
  animation: gridPulse 3s ease-in-out infinite;
  pointer-events: none;
}

@keyframes gridPulse {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 1; }
}

.scanline {
  position: absolute;
  width: 100%;
  height: 4px;
  background: rgba(0, 240, 255, 0.08);
  animation: scanline 4s linear infinite;
  pointer-events: none;
  z-index: 0;
}

.login-card {
  width: 420px;
  padding: 50px 40px;
  background: rgba(14, 8, 34, 0.85);
  backdrop-filter: blur(16px);
  border: 1.5px solid rgba(0, 240, 255, 0.25);
  border-radius: var(--cp-radius-lg);
  position: relative;
  z-index: 1;
  animation: bounceIn 0.6s ease-out;
}

.login-card::before {
  content: '';
  position: absolute;
  top: -4px;
  left: -4px;
  right: -4px;
  bottom: -4px;
  background: linear-gradient(45deg, var(--cp-neon-blue), var(--cp-neon-pink), var(--cp-neon-purple), var(--cp-neon-blue));
  z-index: -1;
  filter: blur(30px);
  opacity: 0.2;
  border-radius: 18px;
  animation: neonPulse 2s ease-in-out infinite;
}

.login-header {
  text-align: center;
  margin-bottom: 40px;
}

.login-header h1 {
  font-size: 48px;
  margin: 0;
  letter-spacing: 12px;
}

.sub-title {
  font-family: var(--cp-font-title);
  font-weight: 500;
  font-size: 14px;
  letter-spacing: 4px;
  margin-top: 8px;
}

.login-btn {
  width: 100%;
  height: 48px;
  font-size: 18px;
}

.register-link {
  text-align: center;
  margin-top: 20px;
  font-family: var(--cp-font-title);
  font-weight: 500;
  font-size: 13px;
  letter-spacing: 2px;
}

.register-link a {
  text-decoration: none;
}
</style>
