<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Docker 镜像管理</h2>
    </div>

    <!-- 主机选择 -->
    <div style="display: flex; gap: 12px; margin-bottom: 16px; align-items: center;">
      <el-select v-model="selectedHostId" placeholder="选择主机" style="width: 220px;" @change="fetchImages">
        <el-option v-for="h in hosts" :key="h.id" :label="`${h.name} (${h.ip})`" :value="h.id" />
      </el-select>
      <el-button class="cp-btn" @click="fetchImages" :disabled="!selectedHostId">刷新</el-button>
      <el-button class="cp-btn cp-btn-purple" @click="openPullDialog" :disabled="!selectedHostId">拉取镜像</el-button>
      <div style="flex: 1;"></div>
      <el-input v-model="search" placeholder="搜索镜像..." style="width: 220px;" clearable size="small" />
    </div>

    <!-- 镜像列表 -->
    <div class="cp-card" style="padding: 16px;">
      <el-table :data="filteredImages" stripe v-loading="loading" size="small">
        <el-table-column type="selection" width="40" />
        <el-table-column prop="Repository" label="仓库" min-width="250" show-overflow-tooltip />
        <el-table-column prop="Tag" label="标签" width="120" />
        <el-table-column prop="ID" label="ID" width="140">
          <template #default="{ row }">
            <span style="font-family: var(--cp-font-mono, monospace); font-size: 12px;">{{ row.ID }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="Size" label="大小" width="100" />
        <el-table-column prop="CreatedSince" label="创建时间" width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
            <el-button size="small" type="danger" plain @click="handleRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 拉取镜像弹窗 -->
    <el-dialog v-model="pullDialogVisible" title="拉取镜像" width="450px" destroy-on-close>
      <el-form label-width="80px">
        <el-form-item label="镜像名称">
          <el-input v-model="pullImage" placeholder="如 nginx:latest 或 redis:7-alpine" />
        </el-form-item>
        <el-form-item label="目标主机">
          <el-checkbox-group v-model="pullTargets">
            <el-checkbox v-for="h in hosts" :key="h.id" :label="h.id">{{ h.name }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pullDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="pulling" @click="handlePull">拉取</el-button>
      </template>
    </el-dialog>

    <!-- 镜像详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" :title="`镜像详情: ${detailName}`" width="70%" top="3vh" destroy-on-close>
      <pre class="code-block" v-loading="detailLoading">{{ detailText }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dockerHostApi, imageApi } from '@/api/docker'

const hosts = ref([])
const selectedHostId = ref(null)
const loading = ref(false)
const images = ref([])
const search = ref('')

const filteredImages = computed(() => {
  if (!search.value) return images.value
  const s = search.value.toLowerCase()
  return images.value.filter(i =>
    (i.Repository || '').toLowerCase().includes(s) ||
    (i.Tag || '').toLowerCase().includes(s)
  )
})

const fetchHosts = async () => {
  try {
    const res = await dockerHostApi.list()
    hosts.value = (res.data.results || res.data).filter(h => h.is_active)
    if (hosts.value.length && !selectedHostId.value) {
      selectedHostId.value = hosts.value[0].id
      fetchImages()
    }
  } catch {}
}

const fetchImages = async () => {
  if (!selectedHostId.value) return
  loading.value = true
  try {
    const res = await imageApi.list(selectedHostId.value)
    images.value = res.data.results || []
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取镜像失败')
  }
  loading.value = false
}

const handleRemove = async (row) => {
  try {
    const name = row.Repository !== '<none>' ? `${row.Repository}:${row.Tag}` : row.ID
    await ElMessageBox.confirm(`确定删除镜像 ${name}？`, '删除', { type: 'error' })
    await imageApi.remove(selectedHostId.value, row.ID, false)
    ElMessage.success('镜像已删除')
    fetchImages()
  } catch (e) {
    if (e !== 'cancel' && e?.response?.data?.error) {
      const err = e.response.data.error
      if (err.includes('image is referenced') || err.includes('image has dependent')) {
        try {
          await ElMessageBox.confirm('镜像正在被使用，强制删除？', '强制删除', { type: 'warning' })
          await imageApi.remove(selectedHostId.value, row.ID, true)
          ElMessage.success('镜像已强制删除')
          fetchImages()
        } catch {}
      } else {
        ElMessage.error(err)
      }
    }
  }
}

// ── 拉取 ──
const pullDialogVisible = ref(false)
const pullImage = ref('')
const pullTargets = ref([])
const pulling = ref(false)

const openPullDialog = () => {
  pullImage.value = ''
  pullTargets.value = selectedHostId.value ? [selectedHostId.value] : []
  pullDialogVisible.value = true
}

const handlePull = async () => {
  if (!pullImage.value) { ElMessage.warning('请输入镜像名称'); return }
  if (!pullTargets.value.length) { ElMessage.warning('请选择目标主机'); return }
  pulling.value = true
  let success = 0
  for (const hid of pullTargets.value) {
    try {
      await imageApi.pull(hid, pullImage.value)
      success++
    } catch (e) {
      const hName = hosts.value.find(h => h.id === hid)?.name || hid
      ElMessage.error(`${hName}: ${e.response?.data?.error || '拉取失败'}`)
    }
  }
  if (success > 0) {
    ElMessage.success(`镜像已在 ${success} 台主机上拉取完成`)
    pullDialogVisible.value = false
    fetchImages()
  }
  pulling.value = false
}

// ── 详情 ──
const detailDialogVisible = ref(false)
const detailName = ref('')
const detailText = ref('')
const detailLoading = ref(false)

const viewDetail = async (row) => {
  detailName.value = row.Repository !== '<none>' ? `${row.Repository}:${row.Tag}` : row.ID
  detailDialogVisible.value = true
  detailLoading.value = true
  try {
    const res = await imageApi.inspect(selectedHostId.value, row.ID)
    detailText.value = JSON.stringify(res.data.result, null, 2)
  } catch {
    detailText.value = '获取详情失败'
  }
  detailLoading.value = false
}

onMounted(fetchHosts)
</script>

<style scoped>
.code-block {
  background: rgba(0, 0, 0, 0.6);
  border: 1px solid #2a1850;
  border-radius: 6px;
  padding: 16px;
  color: #00F0FF;
  font-family: var(--cp-font-mono, monospace);
  font-size: 12px;
  max-height: 65vh;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
