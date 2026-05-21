<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Jenkins 项目</h2>
    </div>

    <div class="search-bar">
      <el-input v-model="search" placeholder="搜索项目名..." style="width: 260px;" clearable @clear="fetchJobs" @keyup.enter="fetchJobs" />
      <el-button class="cp-btn" @click="fetchJobs">搜索</el-button>
      <el-button class="cp-btn cp-btn-purple" @click="fetchJobs">刷新</el-button>
    </div>

    <el-table :data="jobs" stripe v-loading="loading" class="cp-card" style="width: 100%;">
      <el-table-column label="状态" width="70" align="center">
        <template #default="{ row }">
          <span :class="['status-dot', colorClass(row.color)]"></span>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="项目名称" min-width="200" show-overflow-tooltip>
        <template #default="{ row }">
          <el-link type="primary" @click="goDetail(row.name)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column label="健康度" width="100">
        <template #default="{ row }">
          <span v-if="row.healthReport && row.healthReport.length">{{ row.healthReport[0].score }}%</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="最近构建" width="120">
        <template #default="{ row }">
          <span v-if="row.lastBuild">#{{ row.lastBuild.number }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="构建结果" width="110">
        <template #default="{ row }">
          <el-tag v-if="row.lastBuild" :type="resultTagType(row.lastBuild.result)" size="small">
            {{ row.lastBuild.result || '运行中' }}
          </el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="上次构建时间" width="170">
        <template #default="{ row }">
          {{ row.lastBuild ? formatTime(row.lastBuild.timestamp) : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="handleBuild(row)" :disabled="!row.buildable">构建</el-button>
          <el-button class="cp-btn" size="small" @click="goDetail(row.name)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { jenkinsJobApi } from '@/api/jenkins'

const router = useRouter()
const jobs = ref([])
const loading = ref(false)
const search = ref('')

const fetchJobs = async () => {
  loading.value = true
  try {
    const params = {}
    if (search.value) params.search = search.value
    const res = await jenkinsJobApi.list(params)
    jobs.value = res.data.results
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取Job列表失败')
  }
  loading.value = false
}

const handleBuild = (row) => {
  ElMessageBox.confirm(`确定触发构建「${row.name}」？`, '确认构建', { type: 'info' })
    .then(async () => {
      try {
        await jenkinsJobApi.build(row.name)
        ElMessage.success(`已触发构建: ${row.name}`)
        setTimeout(fetchJobs, 2000)
      } catch (e) {
        ElMessage.error(e.response?.data?.error || '触发构建失败')
      }
    }).catch(() => {})
}

const goDetail = (name) => {
  router.push(`/jenkins/jobs/${encodeURIComponent(name)}`)
}

const colorClass = (color) => {
  if (!color) return 'grey'
  if (color.includes('blue')) return 'blue'
  if (color.includes('green')) return 'green'
  if (color.includes('red')) return 'red'
  if (color.includes('yellow')) return 'yellow'
  if (color.includes('anime')) return 'anime'
  if (color === 'disabled' || color === 'notbuilt') return 'grey'
  return 'grey'
}

const resultTagType = (result) => {
  if (!result) return 'warning'
  if (result === 'SUCCESS') return 'success'
  if (result === 'FAILURE') return 'danger'
  if (result === 'UNSTABLE') return 'warning'
  if (result === 'ABORTED') return 'info'
  return ''
}

const formatTime = (ts) => {
  if (!ts) return '-'
  return new Date(ts).toLocaleString('zh-CN')
}

onMounted(fetchJobs)
</script>

<style scoped>
.status-dot {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  vertical-align: middle;
}
.status-dot.blue { background: #409EFF; }
.status-dot.green { background: #39FF14; box-shadow: 0 0 6px #39FF14; }
.status-dot.red { background: #FF4D4F; box-shadow: 0 0 6px #FF4D4F; }
.status-dot.yellow { background: #E6A23C; box-shadow: 0 0 6px #E6A23C; }
.status-dot.grey { background: #666; }
.status-dot.anime { background: #409EFF; animation: pulse-dot 1s infinite; }

@keyframes pulse-dot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
</style>
