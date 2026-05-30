<template>
  <div class="kibana-page">
    <div class="page-header">
      <h2 class="glitch-text">Kibana 可视化</h2>
      <div style="display: flex; gap: 8px; align-items: center;">
        <el-tag v-if="kibanaInfo.version" type="success" effect="dark" size="small">
          Kibana {{ kibanaInfo.version }}
        </el-tag>
        <el-button class="cp-btn cp-btn-purple" size="small" @click="openKibanaFull">
          <el-icon><Link /></el-icon> 打开 Kibana
        </el-button>
      </div>
    </div>

    <!-- 快速导航栏 -->
    <div class="nav-cards" v-loading="infoLoading">
      <div class="nav-card" @click="embedPage('discover')">
        <el-icon :size="28"><Search /></el-icon>
        <span>Discover</span>
        <span class="nav-desc">日志搜索与浏览</span>
      </div>
      <div class="nav-card" @click="embedPage('visualize')">
        <el-icon :size="28"><PieChart /></el-icon>
        <span>Visualize</span>
        <span class="nav-desc">可视化图表</span>
      </div>
      <div class="nav-card" @click="embedPage('dashboards')">
        <el-icon :size="28"><DataBoard /></el-icon>
        <span>Dashboard</span>
        <span class="nav-desc">仪表盘</span>
      </div>
      <div class="nav-card" @click="embedPage('management')">
        <el-icon :size="28"><Setting /></el-icon>
        <span>Management</span>
        <span class="nav-desc">索引模式管理</span>
      </div>
    </div>

    <!-- 已保存的对象列表 -->
    <div class="cp-card" style="padding: 16px; margin-bottom: 16px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <h3 style="color: #eee; margin: 0; font-size: 15px;">已保存的对象</h3>
        <el-button class="cp-btn" size="small" @click="fetchObjects">刷新</el-button>
      </div>

      <el-tabs v-model="objTab">
        <el-tab-pane :label="`仪表盘 (${dashboards.length})`" name="dashboards">
          <div v-if="dashboards.length === 0 && !objectsLoading" class="empty-hint">
            暂无仪表盘，请在 Kibana 中创建
          </div>
          <div v-for="item in dashboards" :key="item.id" class="obj-item" @click="openDashboard(item)">
            <el-icon><DataBoard /></el-icon>
            <div class="obj-info">
              <span class="obj-title">{{ item.title }}</span>
              <span class="obj-desc" v-if="item.description">{{ item.description }}</span>
            </div>
            <el-button size="small" class="cp-btn" @click.stop="embedDashboard(item)">嵌入查看</el-button>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`可视化 (${visualizations.length})`" name="visualizations">
          <div v-if="visualizations.length === 0 && !objectsLoading" class="empty-hint">
            暂无可视化，请在 Kibana 中创建
          </div>
          <div v-for="item in visualizations" :key="item.id" class="obj-item" @click="openVisualization(item)">
            <el-icon><PieChart /></el-icon>
            <div class="obj-info">
              <span class="obj-title">{{ item.title }}</span>
              <span class="obj-desc" v-if="item.description">{{ item.description }}</span>
            </div>
            <el-button size="small" class="cp-btn" @click.stop="embedVisualization(item)">嵌入查看</el-button>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`索引模式 (${indexPatterns.length})`" name="patterns">
          <div v-if="indexPatterns.length === 0 && !objectsLoading" class="empty-hint">
            暂无索引模式
          </div>
          <div v-for="item in indexPatterns" :key="item.id" class="obj-item" @click="discoverPattern(item)">
            <el-icon><Coin /></el-icon>
            <div class="obj-info">
              <span class="obj-title">{{ item.title }}</span>
              <span class="obj-desc">时间字段: {{ item.time_field || '-' }}</span>
            </div>
            <el-button size="small" class="cp-btn" @click.stop="discoverPattern(item)">Discover</el-button>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`已保存搜索 (${searches.length})`" name="searches">
          <div v-if="searches.length === 0 && !objectsLoading" class="empty-hint">
            暂无已保存搜索
          </div>
          <div v-for="item in searches" :key="item.id" class="obj-item" @click="openSearch(item)">
            <el-icon><Search /></el-icon>
            <div class="obj-info">
              <span class="obj-title">{{ item.title }}</span>
              <span class="obj-desc" v-if="item.description">{{ item.description }}</span>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 嵌入的 Kibana iframe -->
    <div v-if="iframeUrl" class="iframe-section cp-card">
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; border-bottom: 1px solid #2a1850;">
        <h3 style="color: #eee; margin: 0; font-size: 14px;">
          {{ iframeTitle }}
        </h3>
        <div style="display: flex; gap: 8px;">
          <el-button size="small" @click="openInNewTab">新窗口打开</el-button>
          <el-button size="small" type="danger" plain @click="closeIframe">关闭</el-button>
        </div>
      </div>
      <iframe
        :src="iframeUrl"
        class="kibana-iframe"
        frameborder="0"
        allowfullscreen
      ></iframe>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { kibanaApi } from '@/api/elasticsearch'

const kibanaInfo = ref({})
const infoLoading = ref(false)
const kibanaUrl = ref('')

const objTab = ref('dashboards')
const objectsLoading = ref(false)
const dashboards = ref([])
const visualizations = ref([])
const indexPatterns = ref([])
const searches = ref([])

const iframeUrl = ref('')
const iframeTitle = ref('')

const fetchInfo = async () => {
  infoLoading.value = true
  try {
    const res = await kibanaApi.info()
    kibanaInfo.value = res.data
    kibanaUrl.value = res.data.url || ''
  } catch (e) {
    if (e.response?.data?.error) {
      ElMessage.warning('请先在 ES配置 中设置 Kibana 地址')
    }
  }
  infoLoading.value = false
}

const fetchObjects = async () => {
  objectsLoading.value = true
  try {
    const [dashRes, visRes, patRes, searchRes] = await Promise.all([
      kibanaApi.dashboards(),
      kibanaApi.visualizations(),
      kibanaApi.indexPatterns(),
      kibanaApi.searches(),
    ])
    dashboards.value = dashRes.data.results || []
    visualizations.value = visRes.data.results || []
    indexPatterns.value = patRes.data.results || []
    searches.value = searchRes.data.results || []
  } catch {}
  objectsLoading.value = false
}

// ── 嵌入操作 ──
const embedPage = (page) => {
  if (!kibanaUrl.value) { ElMessage.warning('未配置 Kibana 地址'); return }
  const pageMap = {
    discover: '/app/kibana#/discover',
    visualize: '/app/kibana#/visualize',
    dashboards: '/app/kibana#/dashboards',
    management: '/app/kibana#/management/kibana/index',
  }
  const path = pageMap[page] || `/app/kibana#/${page}`
  iframeUrl.value = `${kibanaUrl.value}${path}?embed=true`
  iframeTitle.value = page.charAt(0).toUpperCase() + page.slice(1)
}

const embedDashboard = (item) => {
  if (!kibanaUrl.value) return
  iframeUrl.value = `${kibanaUrl.value}/app/kibana#/dashboard/${item.id}?embed=true`
  iframeTitle.value = `仪表盘: ${item.title}`
}

const embedVisualization = (item) => {
  if (!kibanaUrl.value) return
  iframeUrl.value = `${kibanaUrl.value}/app/kibana#/visualize/edit/${item.id}?embed=true`
  iframeTitle.value = `可视化: ${item.title}`
}

const discoverPattern = (item) => {
  if (!kibanaUrl.value) return
  iframeUrl.value = `${kibanaUrl.value}/app/kibana#/discover?embed=true&_a=(index:'${item.id}')`
  iframeTitle.value = `Discover: ${item.title}`
}

const openDashboard = (item) => {
  if (!kibanaUrl.value) return
  window.open(`${kibanaUrl.value}/app/kibana#/dashboard/${item.id}`, '_blank')
}

const openVisualization = (item) => {
  if (!kibanaUrl.value) return
  window.open(`${kibanaUrl.value}/app/kibana#/visualize/edit/${item.id}`, '_blank')
}

const openSearch = (item) => {
  if (!kibanaUrl.value) return
  window.open(`${kibanaUrl.value}/app/kibana#/discover/${item.id}`, '_blank')
}

const openKibanaFull = () => {
  if (!kibanaUrl.value) { ElMessage.warning('未配置 Kibana 地址'); return }
  window.open(kibanaUrl.value, '_blank')
}

const openInNewTab = () => {
  if (iframeUrl.value) {
    window.open(iframeUrl.value.replace('embed=true', ''), '_blank')
  }
}

const closeIframe = () => {
  iframeUrl.value = ''
  iframeTitle.value = ''
}

onMounted(() => {
  fetchInfo()
  fetchObjects()
})
</script>

<style scoped>
.nav-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}
.nav-card {
  background: rgba(10, 6, 22, 0.8);
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 20px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  transition: all 0.2s;
  color: #00F0FF;
}
.nav-card:hover {
  border-color: #00F0FF;
  box-shadow: 0 0 16px rgba(0, 240, 255, 0.2);
  transform: translateY(-2px);
}
.nav-card span:first-of-type {
  font-size: 14px;
  font-weight: bold;
  color: #eee;
}
.nav-desc {
  font-size: 11px;
  color: #888;
}

.obj-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-bottom: 1px solid rgba(42, 24, 80, 0.5);
  cursor: pointer;
  transition: background 0.15s;
  color: #00F0FF;
}
.obj-item:hover {
  background: rgba(0, 240, 255, 0.05);
}
.obj-item:last-child {
  border-bottom: none;
}
.obj-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.obj-title {
  color: #eee;
  font-size: 13px;
  font-weight: 500;
}
.obj-desc {
  color: #888;
  font-size: 11px;
}

.empty-hint {
  text-align: center;
  color: #666;
  padding: 30px;
  font-size: 13px;
}

.iframe-section {
  margin-top: 16px;
  overflow: hidden;
}
.kibana-iframe {
  width: 100%;
  height: 75vh;
  border: none;
  background: #fff;
  border-radius: 0 0 8px 8px;
}
</style>
