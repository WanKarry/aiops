<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Elasticsearch 配置</h2>
    </div>

    <div class="cp-card" style="max-width: 650px; padding: 24px;">
      <el-form :model="form" label-width="100px" v-loading="loading">
        <el-form-item label="集群名称">
          <el-input v-model="form.name" placeholder="ES Cluster" />
        </el-form-item>
        <el-form-item label="节点地址">
          <el-input v-model="form.hosts" type="textarea" :rows="3"
            placeholder="多个节点用逗号分隔，如 http://10.0.0.81:9200,http://10.0.0.82:9200,http://10.0.0.83:9200" />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="留空表示无认证" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password :placeholder="instanceId ? '留空不修改' : '密码（可选）'" />
        </el-form-item>
        <el-form-item label="Kibana地址">
          <el-input v-model="form.kibana_url" placeholder="http://10.0.0.86:5601" />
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
import { esClusterApi } from '@/api/elasticsearch'

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)
const instanceId = ref(null)
const form = ref({ name: 'ES Cluster', hosts: '', username: '', password: '', kibana_url: '' })
const testResult = ref(null)

const fetchInstance = async () => {
  loading.value = true
  try {
    const res = await esClusterApi.list()
    const list = res.data.results || res.data
    if (list.length > 0) {
      const inst = list[0]
      instanceId.value = inst.id
      form.value = { name: inst.name, hosts: inst.hosts, username: inst.username, password: '', kibana_url: inst.kibana_url || '' }
    }
  } catch {}
  loading.value = false
}

const handleSave = async () => {
  if (!form.value.hosts) {
    ElMessage.warning('请填写节点地址')
    return
  }
  saving.value = true
  try {
    const data = { ...form.value }
    if (instanceId.value && !data.password) delete data.password
    if (instanceId.value) {
      await esClusterApi.update(instanceId.value, data)
    } else {
      const res = await esClusterApi.create(data)
      instanceId.value = res.data.id
    }
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
  saving.value = false
}

const handleTest = async () => {
  if (!instanceId.value) { ElMessage.warning('请先保存配置'); return }
  testing.value = true
  testResult.value = null
  try {
    const res = await esClusterApi.test(instanceId.value)
    testResult.value = { type: 'success', message: `连接成功 | 集群: ${res.data.cluster_name} | 版本: ${res.data.version}` }
  } catch (e) {
    testResult.value = { type: 'error', message: e.response?.data?.message || '连接失败' }
  }
  testing.value = false
}

onMounted(fetchInstance)
</script>
