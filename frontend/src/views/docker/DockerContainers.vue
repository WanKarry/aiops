<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Docker 容器管理</h2>
      <el-button class="cp-btn cp-btn-purple" @click="fetchOverview">刷新</el-button>
    </div>

    <!-- 主机概览卡片 -->
    <div class="host-cards" v-loading="overviewLoading">
      <div v-for="h in hosts" :key="h.id" class="host-card" :class="{ active: currentHost?.id === h.id, offline: h.status === 'offline' }" @click="selectHost(h)">
        <div class="host-status">
          <span class="status-dot" :class="h.status === 'online' ? 'dot-green' : 'dot-red'"></span>
          <span class="host-name">{{ h.name }}</span>
        </div>
        <div class="host-ip">{{ h.ip }}</div>
        <div class="host-stats" v-if="h.status === 'online'">
          <span class="stat-item"><span class="stat-num neon">{{ h.containers_running || 0 }}</span> 运行</span>
          <span class="stat-item"><span class="stat-num">{{ h.containers_stopped || 0 }}</span> 停止</span>
          <span class="stat-item"><span class="stat-num">{{ h.images || 0 }}</span> 镜像</span>
        </div>
        <div v-else class="host-stats"><span style="color: #FF4D4F;">离线</span></div>
      </div>
    </div>

    <!-- 容器列表 -->
    <div class="cp-card" style="padding: 16px;" v-if="currentHost">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <h3 style="color: #eee; margin: 0; font-size: 15px;">
          {{ currentHost.name }} <span style="color: #888; font-size: 12px;">({{ currentHost.ip }})</span>
        </h3>
        <div style="display: flex; gap: 8px; align-items: center;">
          <el-input v-model="search" placeholder="搜索容器..." style="width: 200px;" clearable size="small" />
          <el-checkbox v-model="showAll" @change="fetchContainers" size="small">显示已停止</el-checkbox>
        </div>
      </div>

      <el-table :data="filteredContainers" stripe v-loading="containersLoading" size="small">
        <el-table-column prop="Names" label="容器名称" min-width="140" show-overflow-tooltip />
        <el-table-column prop="Image" label="镜像" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.State === 'running' ? 'success' : row.State === 'exited' ? 'danger' : 'info'" size="small" effect="dark">
              {{ row.State }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="Ports" label="端口映射" min-width="200" show-overflow-tooltip />
        <el-table-column prop="Status" label="运行时长" width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.State !== 'running'" size="small" type="success" plain @click="handleStart(row)">启动</el-button>
            <el-button v-if="row.State === 'running'" size="small" type="warning" plain @click="handleStop(row)">停止</el-button>
            <el-button v-if="row.State === 'running'" size="small" class="cp-btn" @click="handleRestart(row)">重启</el-button>
            <el-button size="small" @click="viewLogs(row)">日志</el-button>
            <el-button size="small" type="danger" plain @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 资源使用 -->
      <div style="margin-top: 16px;" v-if="statsData.length">
        <h4 style="color: #ccc; margin-bottom: 8px; font-size: 13px;">资源使用</h4>
        <el-table :data="statsData" stripe size="small">
          <el-table-column prop="Name" label="容器" min-width="140" />
          <el-table-column prop="CPUPerc" label="CPU" width="90" />
          <el-table-column prop="MemUsage" label="内存" width="180" />
          <el-table-column prop="MemPerc" label="内存%" width="80" />
          <el-table-column prop="NetIO" label="网络I/O" width="160" />
          <el-table-column prop="BlockIO" label="磁盘I/O" width="160" />
        </el-table>
      </div>
    </div>

    <!-- 日志弹窗 -->
    <el-dialog v-model="logDialogVisible" :title="`容器日志: ${logContainerName}`" width="80%" top="3vh" destroy-on-close>
      <div style="display: flex; gap: 8px; margin-bottom: 12px;">
        <el-select v-model="logTail" size="small" style="width: 120px;" @change="fetchLogs">
          <el-option :value="50" label="50 行" />
          <el-option :value="100" label="100 行" />
          <el-option :value="300" label="300 行" />
          <el-option :value="1000" label="1000 行" />
        </el-select>
        <el-button size="small" class="cp-btn" @click="fetchLogs">刷新</el-button>
      </div>
      <pre class="log-block" v-loading="logLoading">{{ logContent }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { containerApi } from '@/api/docker'

const overviewLoading = ref(false)
const hosts = ref([])
const currentHost = ref(null)
const containersLoading = ref(false)
const containers = ref([])
const showAll = ref(true)
const search = ref('')
const statsData = ref([])

const filteredContainers = computed(() => {
  if (!search.value) return containers.value
  const s = search.value.toLowerCase()
  return containers.value.filter(c =>
    (c.Names || '').toLowerCase().includes(s) ||
    (c.Image || '').toLowerCase().includes(s)
  )
})

const fetchOverview = async () => {
  overviewLoading.value = true
  try {
    const res = await containerApi.overview()
    hosts.value = res.data.results || []
    if (currentHost.value) {
      const updated = hosts.value.find(h => h.id === currentHost.value.id)
      if (updated) currentHost.value = updated
    }
  } catch {}
  overviewLoading.value = false
}

const selectHost = (h) => {
  if (h.status === 'offline') return
  currentHost.value = h
  containers.value = h.containers || []
  fetchStats()
}

const fetchContainers = async () => {
  if (!currentHost.value) return
  containersLoading.value = true
  try {
    const res = await containerApi.list(currentHost.value.id, showAll.value)
    containers.value = res.data.results || []
    fetchStats()
  } catch {}
  containersLoading.value = false
}

const fetchStats = async () => {
  if (!currentHost.value) return
  try {
    const res = await containerApi.stats(currentHost.value.id, '')
    statsData.value = res.data.results || []
  } catch {}
}

const handleStart = async (row) => {
  try {
    await containerApi.start(currentHost.value.id, row.ID)
    ElMessage.success(`${row.Names} 已启动`)
    fetchContainers()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '启动失败')
  }
}

const handleStop = async (row) => {
  try {
    await ElMessageBox.confirm(`确定停止容器 ${row.Names}？`, '确认')
    await containerApi.stop(currentHost.value.id, row.ID)
    ElMessage.success(`${row.Names} 已停止`)
    fetchContainers()
  } catch {}
}

const handleRestart = async (row) => {
  try {
    await containerApi.restart(currentHost.value.id, row.ID)
    ElMessage.success(`${row.Names} 已重启`)
    fetchContainers()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '重启失败')
  }
}

const handleRemove = async (row) => {
  try {
    const force = row.State === 'running'
    const msg = force ? `容器 ${row.Names} 正在运行，将强制删除！` : `确定删除容器 ${row.Names}？`
    await ElMessageBox.confirm(msg, '删除', { type: 'error' })
    await containerApi.remove(currentHost.value.id, row.ID, force)
    ElMessage.success(`${row.Names} 已删除`)
    fetchContainers()
  } catch {}
}

// ── 日志 ──
const logDialogVisible = ref(false)
const logContainerName = ref('')
const logContainerId = ref('')
const logContent = ref('')
const logLoading = ref(false)
const logTail = ref(100)

const viewLogs = (row) => {
  logContainerName.value = row.Names
  logContainerId.value = row.ID
  logDialogVisible.value = true
  fetchLogs()
}

const fetchLogs = async () => {
  logLoading.value = true
  try {
    const res = await containerApi.logs(currentHost.value.id, logContainerId.value, logTail.value)
    logContent.value = res.data.logs || '(无日志)'
  } catch (e) {
    logContent.value = e.response?.data?.error || '获取日志失败'
  }
  logLoading.value = false
}

onMounted(() => {
  fetchOverview()
})
</script>

<style scoped>
.host-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}
.host-card {
  background: rgba(10, 6, 22, 0.8);
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;
}
.host-card:hover { border-color: #00F0FF; }
.host-card.active { border-color: #00F0FF; box-shadow: 0 0 12px rgba(0, 240, 255, 0.2); }
.host-card.offline { opacity: 0.6; }
.host-status { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.host-name { font-size: 14px; font-weight: bold; color: #eee; }
.host-ip { font-size: 12px; color: #888; margin-bottom: 8px; font-family: var(--cp-font-mono, monospace); }
.host-stats { display: flex; gap: 12px; font-size: 12px; color: #aaa; }
.stat-item { display: flex; align-items: center; gap: 3px; }
.stat-num { font-weight: bold; color: #ccc; }
.stat-num.neon { color: #39FF14; }
.status-dot { width: 8px; height: 8px; border-radius: 50%; }
.dot-green { background: #39FF14; box-shadow: 0 0 6px #39FF14; }
.dot-red { background: #FF4D4F; box-shadow: 0 0 6px #FF4D4F; }
.log-block {
  background: rgba(0, 0, 0, 0.8);
  border: 1px solid #2a1850;
  border-radius: 6px;
  padding: 16px;
  color: #39FF14;
  font-family: var(--cp-font-mono, monospace);
  font-size: 12px;
  max-height: 60vh;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
  line-height: 1.6;
}
</style>
