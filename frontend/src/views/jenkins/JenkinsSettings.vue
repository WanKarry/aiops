<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Jenkins 配置</h2>
    </div>

    <div class="cp-card" style="max-width: 600px; padding: 24px;">
      <el-form :model="form" label-width="100px" v-loading="loading">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="Jenkins" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.url" placeholder="http://10.0.0.92:8080" />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="admin" />
        </el-form-item>
        <el-form-item label="密码/Token">
          <el-input v-model="form.password" type="password" show-password :placeholder="instanceId ? '留空不修改' : '请输入密码'" />
        </el-form-item>
        <el-form-item>
          <el-button class="cp-btn" :loading="saving" @click="handleSave">保存</el-button>
          <el-button class="cp-btn cp-btn-purple" :loading="testing" @click="handleTest">测试连接</el-button>
        </el-form-item>
      </el-form>

      <div v-if="testResult" style="margin-top: 16px;">
        <el-alert :title="testResult.message" :type="testResult.type" show-icon :closable="false" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { jenkinsInstanceApi } from '@/api/jenkins'

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)
const instanceId = ref(null)
const form = ref({ name: 'Jenkins', url: '', username: '', password: '' })
const testResult = ref(null)

const fetchInstance = async () => {
  loading.value = true
  try {
    const res = await jenkinsInstanceApi.list()
    const list = res.data.results || res.data
    if (list.length > 0) {
      const inst = list[0]
      instanceId.value = inst.id
      form.value = { name: inst.name, url: inst.url, username: inst.username, password: '' }
    }
  } catch {}
  loading.value = false
}

const handleSave = async () => {
  if (!form.value.url || !form.value.username) {
    ElMessage.warning('请填写地址和用户名')
    return
  }
  saving.value = true
  try {
    const data = { ...form.value }
    if (instanceId.value && !data.password) {
      delete data.password
    }
    if (instanceId.value) {
      await jenkinsInstanceApi.update(instanceId.value, data)
    } else {
      const res = await jenkinsInstanceApi.create(data)
      instanceId.value = res.data.id
    }
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
  saving.value = false
}

const handleTest = async () => {
  if (!instanceId.value) {
    ElMessage.warning('请先保存配置')
    return
  }
  testing.value = true
  testResult.value = null
  try {
    const res = await jenkinsInstanceApi.test(instanceId.value)
    testResult.value = { type: 'success', message: `连接成功 | 模式: ${res.data.mode} | 执行器: ${res.data.num_executors}` }
  } catch (e) {
    testResult.value = { type: 'error', message: e.response?.data?.message || '连接失败' }
  }
  testing.value = false
}

onMounted(fetchInstance)
</script>
