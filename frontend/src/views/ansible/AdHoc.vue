<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// AD-HOC EXECUTE</h2>
    </div>

    <div class="adhoc-layout">
      <div class="adhoc-form-panel cp-card">
        <el-form label-width="100px" style="padding: 20px;">
          <el-form-item label="Ansible节点">
            <el-select v-model="form.ansible_host_id" placeholder="选择Ansible控制节点..." style="width: 100%;" filterable>
              <el-option v-for="h in ansibleHosts" :key="h.id" :label="`${h.name} (${h.ip_address})`" :value="h.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="凭据">
            <el-select v-model="form.credential_id" placeholder="选择凭据..." style="width: 100%;" filterable>
              <el-option v-for="c in credentials" :key="c.id" :label="`${c.name} (${c.username})`" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="主机清单">
            <el-select v-model="form.inventory_id" placeholder="选择主机清单..." style="width: 100%;" filterable>
              <el-option v-for="i in inventories" :key="i.id" :label="i.name" :value="i.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="模块">
            <el-autocomplete
              v-model="form.module"
              :fetch-suggestions="queryModules"
              placeholder="shell"
              style="width: 100%;"
              clearable
            />
          </el-form-item>
          <el-form-item label="参数">
            <el-input v-model="form.args" type="textarea" :rows="3" placeholder="例如: uptime / ls -la /tmp" />
          </el-form-item>
          <el-form-item label="额外变量">
            <el-input v-model="form.extra_vars" placeholder="key=value key2=value2 (可选)" />
          </el-form-item>
          <el-form-item>
            <el-button class="cp-btn" :loading="executing" @click="handleExecute">
              执行
            </el-button>
          </el-form-item>
        </el-form>
      </div>

      <div class="adhoc-result-panel">
        <div class="page-header" style="margin-bottom: 10px;">
          <h3 style="color: var(--cp-neon-blue); font-family: var(--cp-font-title); letter-spacing: 2px; margin: 0;">EXECUTION HISTORY</h3>
        </div>
        <el-table :data="historyData" class="cp-card" stripe size="small" max-height="520">
          <el-table-column label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)" size="small">{{ row.status_display }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="module" label="模块" width="90" />
          <el-table-column prop="args" label="参数" min-width="150" show-overflow-tooltip />
          <el-table-column prop="ansible_host_name" label="节点" width="100" show-overflow-tooltip />
          <el-table-column prop="created_at" label="时间" width="160">
            <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
          </el-table-column>
          <el-table-column label="操作" width="80" fixed="right">
            <template #default="{ row }">
              <el-button class="cp-btn" size="small" @click="viewOutput(row)">查看</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <el-dialog v-model="outputVisible" title="执行输出" width="750px">
      <div class="output-status">
        状态：<el-tag :type="statusType(currentTask?.status)" size="small">{{ currentTask?.status_display }}</el-tag>
        <el-button v-if="currentTask?.status === 'running' || currentTask?.status === 'pending'" class="cp-btn" size="small" style="margin-left: 12px;" @click="refreshOutput">刷新</el-button>
      </div>
      <pre class="output-pre">{{ currentTask?.output || '(暂无输出)' }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAllAnsibleHosts, getAllCredentials, getAllInventories, runAdHoc, getExecutions, getExecution } from '@/api/ansible'

const ANSIBLE_MODULES = [
  'shell', 'command', 'raw', 'script', 'ping', 'setup',
  'copy', 'fetch', 'file', 'template', 'lineinfile', 'blockinfile',
  'yum', 'apt', 'pip', 'dnf', 'package',
  'service', 'systemd', 'cron',
  'user', 'group', 'authorized_key',
  'git', 'unarchive', 'archive',
  'docker_container', 'docker_image',
  'mount', 'hostname', 'sysctl', 'firewalld', 'iptables',
  'debug', 'fail', 'assert', 'wait_for', 'uri', 'get_url',
]

const ansibleHosts = ref([])
const credentials = ref([])
const inventories = ref([])
const executing = ref(false)
const historyData = ref([])
const outputVisible = ref(false)
const currentTask = ref(null)

const form = reactive({
  ansible_host_id: null, credential_id: null, inventory_id: null,
  module: 'shell', args: '', extra_vars: '',
})

const queryModules = (queryString, cb) => {
  const results = queryString
    ? ANSIBLE_MODULES.filter(m => m.toLowerCase().includes(queryString.toLowerCase())).map(m => ({ value: m }))
    : ANSIBLE_MODULES.map(m => ({ value: m }))
  cb(results)
}

const statusType = (s) => {
  if (s === 'success') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  return 'info'
}

const fetchHistory = async () => {
  const res = await getExecutions({ task_type: 'adhoc', page: 1 })
  historyData.value = res.data.results
}

const handleExecute = async () => {
  if (!form.ansible_host_id || !form.credential_id || !form.inventory_id) {
    return ElMessage.warning('请选择Ansible节点、凭据和主机清单')
  }
  executing.value = true
  try {
    await runAdHoc({ ...form })
    ElMessage.success('任务已提交')
    setTimeout(fetchHistory, 1500)
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '执行失败')
  } finally { executing.value = false }
}

const viewOutput = async (row) => {
  const res = await getExecution(row.id)
  currentTask.value = res.data
  outputVisible.value = true
}

const refreshOutput = async () => {
  if (!currentTask.value) return
  const res = await getExecution(currentTask.value.id)
  currentTask.value = res.data
}

onMounted(async () => {
  const [h, c, i] = await Promise.all([getAllAnsibleHosts(), getAllCredentials(), getAllInventories()])
  ansibleHosts.value = h.data
  credentials.value = c.data
  inventories.value = i.data
  fetchHistory()
})
</script>

<style scoped>
.adhoc-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.adhoc-form-panel { padding: 0; min-width: 0; }
.adhoc-result-panel { min-width: 0; overflow: hidden; }
.output-status { margin-bottom: 12px; }
.output-pre {
  background: #0a0616;
  color: #39FF14;
  padding: 16px;
  border-radius: 10px;
  border: 1.5px solid #2a1850;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  max-height: 450px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
@media (max-width: 1100px) {
  .adhoc-layout { grid-template-columns: 1fr; }
}
</style>
