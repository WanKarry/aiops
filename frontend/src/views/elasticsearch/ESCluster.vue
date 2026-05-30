<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Elasticsearch 集群</h2>
      <el-button class="cp-btn cp-btn-purple" @click="refreshAll">刷新</el-button>
    </div>

    <!-- 集群健康 -->
    <div class="health-cards" v-loading="healthLoading">
      <div class="health-card" :class="'health-' + (health.status || 'unknown')">
        <div class="health-label">集群状态</div>
        <div class="health-value">{{ (health.status || '-').toUpperCase() }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">集群名称</div>
        <div class="health-value">{{ health.cluster_name || '-' }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">节点数</div>
        <div class="health-value neon">{{ health.number_of_nodes ?? '-' }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">数据节点</div>
        <div class="health-value neon">{{ health.number_of_data_nodes ?? '-' }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">分片数</div>
        <div class="health-value neon">{{ health.active_shards ?? '-' }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">未分配分片</div>
        <div class="health-value" :class="{ 'text-danger': health.unassigned_shards > 0 }">{{ health.unassigned_shards ?? '-' }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">索引数</div>
        <div class="health-value neon">{{ indexCount }}</div>
      </div>
      <div class="health-card">
        <div class="health-label">文档总数</div>
        <div class="health-value neon">{{ formatNum(totalDocs) }}</div>
      </div>
    </div>

    <!-- Tabs -->
    <el-tabs v-model="activeTab" class="cp-card" style="padding: 16px;" @tab-change="onTabChange">
      <!-- 节点 -->
      <el-tab-pane label="节点" name="nodes">
        <el-table :data="nodes" stripe v-loading="nodesLoading" size="small">
          <el-table-column prop="name" label="节点名称" min-width="120" />
          <el-table-column prop="ip" label="IP地址" width="140" />
          <el-table-column label="角色" width="80">
            <template #default="{ row }">
              <el-tag size="small" v-if="row.master === '*'" type="warning" effect="dark">Master</el-tag>
              <el-tag size="small" v-else>{{ row['node.role'] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="CPU" width="80">
            <template #default="{ row }">
              <span :class="{ 'text-danger': parseInt(row.cpu) > 80 }">{{ row.cpu }}%</span>
            </template>
          </el-table-column>
          <el-table-column label="堆内存" width="80">
            <template #default="{ row }">
              <span :class="{ 'text-danger': parseInt(row['heap.percent']) > 80 }">{{ row['heap.percent'] }}%</span>
            </template>
          </el-table-column>
          <el-table-column label="内存" width="80">
            <template #default="{ row }">
              {{ row['ram.percent'] }}%
            </template>
          </el-table-column>
          <el-table-column label="磁盘使用" width="100">
            <template #default="{ row }">
              <span :class="{ 'text-danger': parseFloat(row['disk.used_percent']) > 80 }">{{ row['disk.used_percent'] ? parseFloat(row['disk.used_percent']).toFixed(1) + '%' : '-' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="负载(1m)" width="90">
            <template #default="{ row }">{{ row.load_1m || '-' }}</template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 索引 -->
      <el-tab-pane label="索引管理" name="indices">
        <div style="display: flex; gap: 10px; margin-bottom: 12px; align-items: center;">
          <el-input v-model="indexSearch" placeholder="搜索索引..." style="width: 240px;" clearable @input="debouncedIndices" />
          <el-checkbox v-model="showSystem" @change="fetchIndices">显示系统索引</el-checkbox>
          <div style="flex:1;"></div>
          <el-button class="cp-btn" size="small" @click="openCreateIndex">+ 创建索引</el-button>
        </div>
        <el-table :data="indices" stripe v-loading="indicesLoading" size="small" @selection-change="onIndexSelect">
          <el-table-column type="selection" width="40" />
          <el-table-column label="健康" width="60" align="center">
            <template #default="{ row }">
              <span :class="['status-dot', 'health-dot-' + row.health]"></span>
            </template>
          </el-table-column>
          <el-table-column prop="index" label="索引名" min-width="220" show-overflow-tooltip />
          <el-table-column prop="status" label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="row.status === 'open' ? 'success' : 'info'" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="pri" label="主分片" width="70" align="center" />
          <el-table-column prop="rep" label="副本" width="60" align="center" />
          <el-table-column prop="docs.count" label="文档数" width="100" align="right" />
          <el-table-column prop="store.size" label="大小" width="100" align="right" />
          <el-table-column label="操作" width="260" fixed="right">
            <template #default="{ row }">
              <el-button size="small" class="cp-btn" @click="viewIndexDetail(row)">查看</el-button>
              <el-button size="small" v-if="row.status === 'open'" type="warning" plain @click="handleCloseIndex(row)">关闭</el-button>
              <el-button size="small" v-else type="success" plain @click="handleOpenIndex(row)">打开</el-button>
              <el-button size="small" type="danger" plain @click="handleDeleteIndex(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="selectedIndices.length" style="margin-top: 12px;">
          <el-button type="danger" plain size="small" @click="handleBatchDelete">批量删除 ({{ selectedIndices.length }})</el-button>
        </div>
      </el-tab-pane>

      <!-- 分片 -->
      <el-tab-pane label="分片" name="shards">
        <div style="margin-bottom: 12px;">
          <el-input v-model="shardIndex" placeholder="按索引名过滤..." style="width: 240px;" clearable @input="debouncedShards" />
        </div>
        <el-table :data="shards" stripe v-loading="shardsLoading" size="small" max-height="500">
          <el-table-column prop="index" label="索引" min-width="200" show-overflow-tooltip />
          <el-table-column prop="shard" label="分片" width="60" align="center" />
          <el-table-column label="类型" width="70" align="center">
            <template #default="{ row }">
              <el-tag :type="row.prirep === 'p' ? 'warning' : 'info'" size="small" effect="dark">{{ row.prirep === 'p' ? '主' : '副' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.state === 'STARTED' ? 'success' : row.state === 'RELOCATING' ? 'warning' : 'danger'" size="small">{{ row.state }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="docs" label="文档数" width="90" align="right" />
          <el-table-column prop="store" label="大小" width="90" align="right" />
          <el-table-column prop="node" label="所在节点" min-width="120" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 创建索引弹窗 -->
    <el-dialog v-model="createDialogVisible" title="创建索引" width="500px" destroy-on-close>
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="索引名称" required>
          <el-input v-model="createForm.name" placeholder="my_index" />
        </el-form-item>
        <el-form-item label="主分片数">
          <el-input-number v-model="createForm.shards" :min="1" :max="50" />
        </el-form-item>
        <el-form-item label="副本数">
          <el-input-number v-model="createForm.replicas" :min="0" :max="10" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="createLoading" @click="handleCreateIndex">创建</el-button>
      </template>
    </el-dialog>

    <!-- 索引详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" :title="`索引: ${detailIndex}`" width="85%" top="3vh" destroy-on-close>
      <el-tabs v-model="detailTab" @tab-change="onDetailTabChange">
        <el-tab-pane label="文档浏览" name="docs">
          <el-table :data="indexDocs" stripe v-loading="docsLoading" size="small" max-height="450">
            <el-table-column prop="_id" label="_id" width="200" show-overflow-tooltip />
            <el-table-column label="内容" min-width="500">
              <template #default="{ row }">
                <span class="doc-json">{{ formatDoc(row) }}</span>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top: 12px; display: flex; justify-content: space-between; align-items: center;">
            <span style="color: #999; font-size: 12px;">共 {{ docTotal }} 条文档</span>
            <el-pagination small layout="prev, pager, next" :total="docTotal" :page-size="20" v-model:current-page="docPage" @current-change="fetchDocs" />
          </div>
        </el-tab-pane>
        <el-tab-pane label="Mappings" name="mappings">
          <pre class="code-block" v-loading="mappingsLoading">{{ mappingsText }}</pre>
        </el-tab-pane>
        <el-tab-pane label="Settings" name="settings">
          <pre class="code-block" v-loading="settingsLoading">{{ settingsText }}</pre>
        </el-tab-pane>
        <el-tab-pane label="分片分布" name="index-shards">
          <el-table :data="indexShards" stripe v-loading="indexShardsLoading" size="small" max-height="400">
            <el-table-column prop="shard" label="分片" width="60" align="center" />
            <el-table-column label="类型" width="70">
              <template #default="{ row }">
                <el-tag :type="row.prirep === 'p' ? 'warning' : 'info'" size="small" effect="dark">{{ row.prirep === 'p' ? '主' : '副' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.state === 'STARTED' ? 'success' : 'danger'" size="small">{{ row.state }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="docs" label="文档" width="90" align="right" />
            <el-table-column prop="store" label="大小" width="90" align="right" />
            <el-table-column prop="node" label="节点" min-width="120" />
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { esManageApi } from '@/api/elasticsearch'

// ── 集群健康 ──
const health = ref({})
const healthLoading = ref(false)
const indexCount = computed(() => indices.value.length)
const totalDocs = computed(() => indices.value.reduce((s, i) => s + parseInt(i['docs.count'] || 0), 0))

const fetchHealth = async () => {
  healthLoading.value = true
  try {
    const res = await esManageApi.health()
    health.value = res.data
  } catch {}
  healthLoading.value = false
}

const formatNum = (n) => {
  if (n >= 1000000000) return (n / 1000000000).toFixed(1) + 'B'
  if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'K'
  return String(n)
}

// ── Tabs ──
const activeTab = ref('nodes')
const onTabChange = (tab) => {
  if (tab === 'nodes') fetchNodes()
  else if (tab === 'indices') fetchIndices()
  else if (tab === 'shards') fetchShards()
}

// ── 节点 ──
const nodes = ref([])
const nodesLoading = ref(false)

const fetchNodes = async () => {
  nodesLoading.value = true
  try {
    const res = await esManageApi.nodes()
    nodes.value = res.data.results || []
  } catch {}
  nodesLoading.value = false
}

// ── 索引 ──
const indices = ref([])
const indicesLoading = ref(false)
const indexSearch = ref('')
const showSystem = ref(false)
const selectedIndices = ref([])

let indexTimer = null
const debouncedIndices = () => {
  clearTimeout(indexTimer)
  indexTimer = setTimeout(fetchIndices, 300)
}

const fetchIndices = async () => {
  indicesLoading.value = true
  try {
    const params = { system: showSystem.value ? '1' : '0' }
    if (indexSearch.value) params.search = indexSearch.value
    const res = await esManageApi.indices(params)
    indices.value = res.data.results || []
  } catch {}
  indicesLoading.value = false
}

const onIndexSelect = (rows) => { selectedIndices.value = rows }

const handleCloseIndex = async (row) => {
  try {
    await ElMessageBox.confirm(`确定关闭索引 ${row.index} ？关闭后无法读写`, '确认', { type: 'warning' })
    await esManageApi.closeIndex(row.index)
    ElMessage.success('已关闭')
    fetchIndices()
  } catch {}
}

const handleOpenIndex = async (row) => {
  try {
    await esManageApi.openIndex(row.index)
    ElMessage.success('已打开')
    fetchIndices()
  } catch {}
}

const handleDeleteIndex = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除索引 ${row.index} ？此操作不可恢复！`, '删除', { type: 'error' })
    await esManageApi.deleteIndex(row.index)
    ElMessage.success('已删除')
    fetchIndices()
  } catch {}
}

const handleBatchDelete = async () => {
  try {
    const names = selectedIndices.value.map(r => r.index)
    await ElMessageBox.confirm(`确定删除选中的 ${names.length} 个索引？`, '批量删除', { type: 'error' })
    for (const name of names) {
      await esManageApi.deleteIndex(name)
    }
    ElMessage.success(`已删除 ${names.length} 个索引`)
    selectedIndices.value = []
    fetchIndices()
  } catch {}
}

// ── 创建索引 ──
const createDialogVisible = ref(false)
const createLoading = ref(false)
const createForm = ref({ name: '', shards: 1, replicas: 1 })

const openCreateIndex = () => {
  createForm.value = { name: '', shards: 1, replicas: 1 }
  createDialogVisible.value = true
}

const handleCreateIndex = async () => {
  if (!createForm.value.name) {
    ElMessage.warning('请输入索引名称')
    return
  }
  createLoading.value = true
  try {
    await esManageApi.createIndex({
      name: createForm.value.name,
      settings: {
        number_of_shards: createForm.value.shards,
        number_of_replicas: createForm.value.replicas,
      },
    })
    ElMessage.success('创建成功')
    createDialogVisible.value = false
    fetchIndices()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
  createLoading.value = false
}

// ── 分片 ──
const shards = ref([])
const shardsLoading = ref(false)
const shardIndex = ref('')

let shardTimer = null
const debouncedShards = () => {
  clearTimeout(shardTimer)
  shardTimer = setTimeout(fetchShards, 300)
}

const fetchShards = async () => {
  shardsLoading.value = true
  try {
    const res = await esManageApi.shards(shardIndex.value || '')
    shards.value = res.data.results || []
  } catch {}
  shardsLoading.value = false
}

// ── 索引详情 ──
const detailDialogVisible = ref(false)
const detailIndex = ref('')
const detailTab = ref('docs')

const indexDocs = ref([])
const docsLoading = ref(false)
const docTotal = ref(0)
const docPage = ref(1)

const mappingsText = ref('')
const mappingsLoading = ref(false)
const settingsText = ref('')
const settingsLoading = ref(false)
const indexShards = ref([])
const indexShardsLoading = ref(false)

const viewIndexDetail = (row) => {
  detailIndex.value = row.index
  detailTab.value = 'docs'
  detailDialogVisible.value = true
  docPage.value = 1
  fetchDocs()
}

const onDetailTabChange = (tab) => {
  if (tab === 'docs') fetchDocs()
  else if (tab === 'mappings') fetchMappings()
  else if (tab === 'settings') fetchSettings()
  else if (tab === 'index-shards') fetchIndexShards()
}

const fetchDocs = async () => {
  docsLoading.value = true
  try {
    const res = await esManageApi.indexDocs(detailIndex.value, { size: 20, from: (docPage.value - 1) * 20 })
    indexDocs.value = res.data.results || []
    docTotal.value = res.data.total || 0
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取文档失败')
  }
  docsLoading.value = false
}

const fetchMappings = async () => {
  mappingsLoading.value = true
  try {
    const res = await esManageApi.indexMappings(detailIndex.value)
    mappingsText.value = JSON.stringify(res.data, null, 2)
  } catch {}
  mappingsLoading.value = false
}

const fetchSettings = async () => {
  settingsLoading.value = true
  try {
    const res = await esManageApi.indexSettings(detailIndex.value)
    settingsText.value = JSON.stringify(res.data, null, 2)
  } catch {}
  settingsLoading.value = false
}

const fetchIndexShards = async () => {
  indexShardsLoading.value = true
  try {
    const res = await esManageApi.shards(detailIndex.value)
    indexShards.value = res.data.results || []
  } catch {}
  indexShardsLoading.value = false
}

const formatDoc = (row) => {
  const { _id, ...rest } = row
  const str = JSON.stringify(rest)
  return str.length > 300 ? str.substring(0, 300) + '...' : str
}

// ── 全局刷新 ──
const refreshAll = () => {
  fetchHealth()
  if (activeTab.value === 'nodes') fetchNodes()
  else if (activeTab.value === 'indices') fetchIndices()
  else if (activeTab.value === 'shards') fetchShards()
}

onMounted(() => {
  fetchHealth()
  fetchNodes()
  fetchIndices()
})
</script>

<style scoped>
.health-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}
.health-card {
  background: rgba(10, 6, 22, 0.8);
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}
.health-label {
  font-size: 12px;
  color: #888;
  margin-bottom: 6px;
}
.health-value {
  font-size: 20px;
  font-weight: bold;
  color: #eee;
  font-family: var(--cp-font-mono, monospace);
}
.health-value.neon { color: #00F0FF; }
.health-value.text-danger { color: #FF4D4F; }
.health-green { border-color: #39FF14; }
.health-green .health-value { color: #39FF14; }
.health-yellow { border-color: #FFC107; }
.health-yellow .health-value { color: #FFC107; }
.health-red { border-color: #FF4D4F; }
.health-red .health-value { color: #FF4D4F; }

.status-dot {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
}
.health-dot-green { background: #39FF14; box-shadow: 0 0 6px #39FF14; }
.health-dot-yellow { background: #FFC107; box-shadow: 0 0 6px #FFC107; }
.health-dot-red { background: #FF4D4F; box-shadow: 0 0 6px #FF4D4F; }

.text-danger { color: #FF4D4F !important; }

.doc-json {
  font-family: var(--cp-font-mono, monospace);
  font-size: 12px;
  color: #ccc;
  word-break: break-all;
}
.code-block {
  background: rgba(0, 0, 0, 0.6);
  border: 1px solid #2a1850;
  border-radius: 6px;
  padding: 16px;
  color: #00F0FF;
  font-family: var(--cp-font-mono, monospace);
  font-size: 12px;
  max-height: 500px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
