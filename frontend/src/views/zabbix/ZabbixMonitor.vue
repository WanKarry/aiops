<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Zabbix 监控</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn" @click="openAddDialog">+ 添加主机</el-button>
        <el-button class="cp-btn cp-btn-purple" @click="openSyncDialog">同步主机</el-button>
      </div>
    </div>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input v-model="search" placeholder="搜索主机名..." style="width: 260px;" clearable @input="debouncedFetch" />
      <el-button v-if="selectedRows.length" type="danger" plain size="small" @click="handleBatchDelete">
        批量删除 ({{ selectedRows.length }})
      </el-button>
      <el-button class="cp-btn cp-btn-purple" @click="fetchHosts">刷新</el-button>
    </div>

    <!-- 主机列表 -->
    <el-table :data="hosts" stripe v-loading="loading" class="cp-card" style="width: 100%;" @selection-change="onSelectionChange">
      <el-table-column type="selection" width="45" />
      <el-table-column label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === '0' ? 'success' : 'danger'" size="small" effect="dark">
            {{ row.status === '0' ? '已启用' : '已禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="可用性" width="80" align="center">
        <template #default="{ row }">
          <span :class="['status-dot', row.available === '1' ? 'green' : row.available === '2' ? 'red' : 'gray']"></span>
        </template>
      </el-table-column>
      <el-table-column prop="host" label="主机名" min-width="140" show-overflow-tooltip />
      <el-table-column prop="name" label="可见名称" min-width="160" show-overflow-tooltip />
      <el-table-column label="IP地址" width="140">
        <template #default="{ row }">
          {{ getHostIp(row) }}
        </template>
      </el-table-column>
      <el-table-column label="主机组" min-width="140">
        <template #default="{ row }">
          {{ (row.groups || []).map(g => g.name).join(', ') }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="openDetailDialog(row)">监控详情</el-button>
          <el-button size="small" :type="row.status === '0' ? 'warning' : 'success'" plain @click="handleToggleStatus(row)">
            {{ row.status === '0' ? '禁用' : '启用' }}
          </el-button>
          <el-button type="danger" size="small" plain @click="handleDeleteOne(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 监控详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" :title="`${currentHost?.name || currentHost?.host} - 监控详情`" width="88%" top="3vh" destroy-on-close>
      <el-tabs v-model="detailTab" @tab-change="onTabChange">
        <!-- 最新数据 -->
        <el-tab-pane label="最新数据" name="latest">
          <div style="margin-bottom: 12px;">
            <el-input v-model="latestSearch" placeholder="搜索监控项..." style="width: 260px;" clearable @input="debouncedLatest" />
          </div>
          <el-table :data="latestData" stripe v-loading="latestLoading" max-height="500" size="small">
            <el-table-column prop="name" label="监控项" min-width="260" show-overflow-tooltip />
            <el-table-column prop="key_" label="Key" min-width="200" show-overflow-tooltip />
            <el-table-column label="最新值" min-width="160">
              <template #default="{ row }">
                <span class="neon-value">{{ formatValue(row) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="lastclock_fmt" label="更新时间" width="170" />
          </el-table>
        </el-tab-pane>

        <!-- 监控图形 -->
        <el-tab-pane label="监控图形" name="graphs">
          <div style="margin-bottom: 12px; display: flex; gap: 12px; align-items: center;">
            <el-select v-model="graphPeriod" style="width: 160px;" @change="loadSelectedGraphs">
              <el-option label="最近1小时" value="3600" />
              <el-option label="最近3小时" value="10800" />
              <el-option label="最近6小时" value="21600" />
              <el-option label="最近12小时" value="43200" />
              <el-option label="最近1天" value="86400" />
              <el-option label="最近7天" value="604800" />
            </el-select>
            <el-button class="cp-btn" @click="loadSelectedGraphs" :loading="graphLoading" size="small">刷新图形</el-button>
          </div>
          <div v-if="graphList.length === 0 && !graphListLoading" style="color: #999; text-align: center; padding: 40px;">
            该主机暂无图形
          </div>
          <div v-loading="graphListLoading">
            <div v-for="g in graphList" :key="g.graphid" class="graph-card">
              <h4 class="graph-title">{{ g.name }}</h4>
              <div v-if="graphImages[g.graphid]" class="graph-img-wrapper">
                <img :src="graphImages[g.graphid]" :alt="g.name" class="graph-img" />
              </div>
              <div v-else-if="graphImages[g.graphid] === null" class="graph-loading" style="color: #f56c6c;">加载失败</div>
              <div v-else class="graph-loading">
                <el-icon class="is-loading"><Loading /></el-icon> 加载中...
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- 告警/问题 -->
        <el-tab-pane label="告警信息" name="problems">
          <div style="margin-bottom: 12px;">
            <el-switch v-model="showAllProblems" active-text="显示所有" inactive-text="仅未解决" @change="fetchProblems" />
          </div>
          <el-table :data="problemList" stripe v-loading="problemsLoading" max-height="500" size="small">
            <el-table-column label="级别" width="100">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small" effect="dark">{{ row.severity_label }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="问题描述" min-width="300" show-overflow-tooltip />
            <el-table-column prop="time" label="发生时间" width="170" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag v-if="row.resolved_time" type="success" size="small">已解决</el-tag>
                <el-tag v-else type="danger" size="small" effect="dark">进行中</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="resolved_time" label="解决时间" width="170" />
          </el-table>
          <div v-if="problemList.length === 0 && !problemsLoading" style="color: #67c23a; text-align: center; padding: 40px;">
            当前无告警信息
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>

    <!-- 添加主机弹窗 -->
    <el-dialog v-model="addDialogVisible" title="添加被监控主机" width="500px" destroy-on-close>
      <el-form :model="addForm" label-width="90px">
        <el-form-item label="主机名" required>
          <el-input v-model="addForm.host" placeholder="唯一标识，如 web01" />
        </el-form-item>
        <el-form-item label="可见名称">
          <el-input v-model="addForm.name" placeholder="显示名称（可选）" />
        </el-form-item>
        <el-form-item label="IP地址" required>
          <el-input v-model="addForm.ip" placeholder="如 192.168.1.10" />
        </el-form-item>
        <el-form-item label="主机组" required>
          <el-select v-model="addForm.groups" multiple placeholder="选择主机组" style="width: 100%;" v-loading="groupsLoading">
            <el-option v-for="g in hostgroups" :key="g.groupid" :label="g.name" :value="g.groupid" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="addLoading" @click="handleCreateHost">确定</el-button>
      </template>
    </el-dialog>

    <!-- 同步弹窗 -->
    <el-dialog v-model="syncDialogVisible" title="同步主机" width="500px" destroy-on-close>
      <div style="display: flex; flex-direction: column; gap: 16px;">
        <div class="sync-section">
          <h4 style="margin-bottom: 8px; color: #eee;">CMDB → Zabbix</h4>
          <p style="font-size: 12px; color: #999; margin-bottom: 8px;">将CMDB中未关联的主机同步创建到Zabbix</p>
          <el-form-item label="目标主机组" label-width="90px">
            <el-select v-model="syncGroupId" placeholder="选择主机组" style="width: 100%;" v-loading="groupsLoading">
              <el-option v-for="g in hostgroups" :key="g.groupid" :label="g.name" :value="g.groupid" />
            </el-select>
          </el-form-item>
          <el-button class="cp-btn" :loading="syncToLoading" @click="handleSyncToZabbix" :disabled="!syncGroupId">同步到 Zabbix</el-button>
        </div>
        <el-divider />
        <div class="sync-section">
          <h4 style="margin-bottom: 8px; color: #eee;">Zabbix → CMDB</h4>
          <p style="font-size: 12px; color: #999; margin-bottom: 8px;">将Zabbix中的主机导入到CMDB（已存在的IP会自动关联）</p>
          <el-button class="cp-btn cp-btn-purple" :loading="syncFromLoading" @click="handleSyncFromZabbix">从 Zabbix 导入</el-button>
        </div>
      </div>
      <div v-if="syncResult" style="margin-top: 16px;">
        <el-alert :title="syncResult" type="success" show-icon :closable="false" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { zabbixHostApi } from '@/api/zabbix'

// ── 主机列表 ──
const hosts = ref([])
const loading = ref(false)
const search = ref('')
const selectedRows = ref([])

let debounceTimer = null
const debouncedFetch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(fetchHosts, 300)
}

const onSelectionChange = (rows) => { selectedRows.value = rows }

const fetchHosts = async () => {
  loading.value = true
  try {
    const params = {}
    if (search.value) params.search = search.value
    const res = await zabbixHostApi.list(params)
    hosts.value = res.data.results || []
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取主机列表失败')
  }
  loading.value = false
}

const getHostIp = (row) => {
  const ifaces = row.interfaces || []
  if (ifaces.length) return ifaces[0].ip
  return '-'
}

// ── 启用 / 禁用 ──
const handleToggleStatus = async (row) => {
  const newStatus = row.status === '0' ? 1 : 0
  const label = newStatus === 0 ? '启用' : '禁用'
  try {
    await ElMessageBox.confirm(`确定要${label}主机 ${row.host} 吗？`, '确认', { type: 'warning' })
    await zabbixHostApi.toggleStatus(row.hostid, newStatus)
    ElMessage.success(`${label}成功`)
    fetchHosts()
  } catch {}
}

// ── 删除 ──
const handleDeleteOne = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要从Zabbix中删除主机 ${row.host} 吗？此操作不可恢复！`, '删除确认', { type: 'error' })
    await zabbixHostApi.deleteHosts([row.hostid])
    ElMessage.success('删除成功')
    fetchHosts()
  } catch {}
}

const handleBatchDelete = async () => {
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedRows.value.length} 台主机吗？此操作不可恢复！`, '批量删除', { type: 'error' })
    const ids = selectedRows.value.map(r => r.hostid)
    await zabbixHostApi.deleteHosts(ids)
    ElMessage.success(`已删除 ${ids.length} 台主机`)
    selectedRows.value = []
    fetchHosts()
  } catch {}
}

// ── 监控详情弹窗 ──
const detailDialogVisible = ref(false)
const detailTab = ref('latest')
const currentHost = ref(null)

const openDetailDialog = (row) => {
  currentHost.value = row
  detailTab.value = 'latest'
  detailDialogVisible.value = true
  fetchLatestData()
}

const onTabChange = (tab) => {
  if (tab === 'latest') fetchLatestData()
  else if (tab === 'graphs') fetchGraphs()
  else if (tab === 'problems') fetchProblems()
}

// ── 最新数据 ──
const latestData = ref([])
const latestLoading = ref(false)
const latestSearch = ref('')

let latestTimer = null
const debouncedLatest = () => {
  clearTimeout(latestTimer)
  latestTimer = setTimeout(fetchLatestData, 300)
}

const fetchLatestData = async () => {
  if (!currentHost.value) return
  latestLoading.value = true
  try {
    const params = {}
    if (latestSearch.value) params.search = latestSearch.value
    const res = await zabbixHostApi.latestData(currentHost.value.hostid, params)
    latestData.value = res.data.results || []
  } catch {}
  latestLoading.value = false
}

const formatValue = (item) => {
  const v = item.lastvalue
  const u = item.units || ''
  if (!v) return '-'
  if (u === 'B' || u === 'Bps') {
    const num = parseFloat(v)
    if (num > 1073741824) return (num / 1073741824).toFixed(2) + ' GB'
    if (num > 1048576) return (num / 1048576).toFixed(2) + ' MB'
    if (num > 1024) return (num / 1024).toFixed(2) + ' KB'
    return num + ' B'
  }
  if (u === '%') return parseFloat(v).toFixed(2) + '%'
  if (u === 's') {
    const num = parseFloat(v)
    if (num > 86400) return (num / 86400).toFixed(1) + ' 天'
    if (num > 3600) return (num / 3600).toFixed(1) + ' 小时'
    if (num > 60) return (num / 60).toFixed(1) + ' 分钟'
    return num.toFixed(1) + ' 秒'
  }
  if (u === 'uptime') {
    const num = parseInt(v)
    const d = Math.floor(num / 86400)
    const h = Math.floor((num % 86400) / 3600)
    const m = Math.floor((num % 3600) / 60)
    return `${d}天 ${h}时 ${m}分`
  }
  return v + (u ? ' ' + u : '')
}

// ── 图形 ──
const graphList = ref([])
const graphListLoading = ref(false)
const graphImages = ref({})
const graphLoading = ref(false)
const graphPeriod = ref('3600')

const fetchGraphs = async () => {
  if (!currentHost.value) return
  graphList.value = []
  graphImages.value = {}
  graphListLoading.value = true
  try {
    const res = await zabbixHostApi.graphs(currentHost.value.hostid)
    graphList.value = res.data.results || []
    loadSelectedGraphs()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取图形列表失败')
  }
  graphListLoading.value = false
}

const loadSelectedGraphs = async () => {
  graphLoading.value = true
  graphImages.value = {}
  const promises = graphList.value.map(async (g) => {
    try {
      const res = await zabbixHostApi.graphImage(g.graphid, { period: graphPeriod.value, width: 900, height: 200 })
      graphImages.value[g.graphid] = res.data.image
    } catch {
      graphImages.value[g.graphid] = null
    }
  })
  await Promise.all(promises)
  graphLoading.value = false
}

// ── 告警 ──
const problemList = ref([])
const problemsLoading = ref(false)
const showAllProblems = ref(false)

const fetchProblems = async () => {
  if (!currentHost.value) return
  problemsLoading.value = true
  try {
    const res = await zabbixHostApi.problems(currentHost.value.hostid, {
      unresolved: showAllProblems.value ? '0' : '1',
    })
    problemList.value = res.data.results || []
  } catch {}
  problemsLoading.value = false
}

const severityType = (s) => {
  const map = { '0': 'info', '1': 'info', '2': 'warning', '3': 'warning', '4': 'danger', '5': 'danger' }
  return map[s] || 'info'
}

// ── 添加主机 ──
const addDialogVisible = ref(false)
const addLoading = ref(false)
const addForm = ref({ host: '', name: '', ip: '', groups: [] })
const hostgroups = ref([])
const groupsLoading = ref(false)

const fetchHostgroups = async () => {
  groupsLoading.value = true
  try {
    const res = await zabbixHostApi.hostgroups()
    hostgroups.value = res.data.results || []
  } catch {}
  groupsLoading.value = false
}

const openAddDialog = () => {
  addForm.value = { host: '', name: '', ip: '', groups: [] }
  addDialogVisible.value = true
  if (!hostgroups.value.length) fetchHostgroups()
}

const handleCreateHost = async () => {
  const { host, ip, groups } = addForm.value
  if (!host || !ip || !groups.length) {
    ElMessage.warning('请填写主机名、IP和主机组')
    return
  }
  addLoading.value = true
  try {
    await zabbixHostApi.createHost(addForm.value)
    ElMessage.success('创建成功')
    addDialogVisible.value = false
    fetchHosts()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
  addLoading.value = false
}

// ── 同步 ──
const syncDialogVisible = ref(false)
const syncGroupId = ref('')
const syncToLoading = ref(false)
const syncFromLoading = ref(false)
const syncResult = ref('')

const openSyncDialog = () => {
  syncResult.value = ''
  syncDialogVisible.value = true
  if (!hostgroups.value.length) fetchHostgroups()
}

const handleSyncToZabbix = async () => {
  syncToLoading.value = true
  syncResult.value = ''
  try {
    const res = await zabbixHostApi.syncToZabbix({ group_id: syncGroupId.value })
    syncResult.value = res.data.detail
    fetchHosts()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '同步失败')
  }
  syncToLoading.value = false
}

const handleSyncFromZabbix = async () => {
  syncFromLoading.value = true
  syncResult.value = ''
  try {
    const res = await zabbixHostApi.syncFromZabbix()
    syncResult.value = res.data.detail
    fetchHosts()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '同步失败')
  }
  syncFromLoading.value = false
}

onMounted(fetchHosts)
</script>

<style scoped>
.status-dot {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
}
.status-dot.green { background: #39FF14; box-shadow: 0 0 6px #39FF14; }
.status-dot.red { background: #FF4D4F; box-shadow: 0 0 6px #FF4D4F; }
.status-dot.gray { background: #666; }

.neon-value {
  color: #00F0FF;
  font-family: var(--cp-font-mono, monospace);
  font-size: 13px;
}

.graph-card {
  background: rgba(10, 6, 22, 0.8);
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}
.graph-title {
  color: #eee;
  font-size: 14px;
  margin-bottom: 12px;
  font-family: var(--cp-font-title);
}
.graph-img-wrapper {
  text-align: center;
}
.graph-img {
  max-width: 100%;
  border-radius: 4px;
}
.graph-loading {
  text-align: center;
  color: #888;
  padding: 20px;
}
.sync-section {
  padding: 12px;
  background: rgba(10, 6, 22, 0.6);
  border: 1px solid #2a1850;
  border-radius: 8px;
}
</style>
