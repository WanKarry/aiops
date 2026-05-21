<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// GITLAB PROJECTS</h2>
      <el-button class="cp-btn" @click="showCreateDialog = true">+ NEW PROJECT</el-button>
    </div>

    <div class="search-bar">
      <el-input
        v-model="searchText"
        placeholder="搜索项目..."
        prefix-icon="Search"
        style="width: 300px;"
        clearable
        @input="debouncedFetch"
      />
    </div>

    <el-table :data="projects" class="cyber-table" stripe v-loading="loading">
      <el-table-column label="项目" min-width="280">
        <template #default="{ row }">
          <div style="display: flex; align-items: center; gap: 10px;">
            <el-avatar v-if="row.avatar_url" :src="row.avatar_url" :size="32" />
            <div v-else class="project-avatar">{{ (row.name || '?')[0].toUpperCase() }}</div>
            <div>
              <router-link :to="`/gitlab/projects/${row.id}`" class="project-link">
                {{ row.path_with_namespace }}
              </router-link>
              <div class="project-desc">{{ row.description || '暂无描述' }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="默认分支" width="140">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.default_branch || '-' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="可见性" width="100">
        <template #default="{ row }">
          <el-tag :type="visibilityType(row.visibility)" size="small">{{ visibilityLabel(row.visibility) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Stars" width="80" prop="star_count" />
      <el-table-column label="Forks" width="80" prop="forks_count" />
      <el-table-column label="最后活动" width="180">
        <template #default="{ row }">
          {{ formatTime(row.last_activity_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display: flex; justify-content: center; margin-top: 16px;">
      <el-pagination
        v-model:current-page="page"
        :page-size="20"
        :total="total"
        layout="prev, pager, next"
        @current-change="fetchData"
      />
    </div>

    <!-- 创建项目 -->
    <el-dialog v-model="showCreateDialog" title="创建项目" width="500px" class="cyber-dialog">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="100px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="createForm.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="可见性">
          <el-select v-model="createForm.visibility">
            <el-option label="私有" value="private" />
            <el-option label="内部" value="internal" />
            <el-option label="公开" value="public" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始化README">
          <el-switch v-model="createForm.initialize_with_readme" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button class="cp-btn" :loading="createLoading" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { gitlabProjectApi } from '@/api/gitlab'
import { formatTime } from '@/utils/formatters'

const projects = ref([])
const total = ref(0)
const page = ref(1)
const searchText = ref('')
const loading = ref(false)

const showCreateDialog = ref(false)
const createFormRef = ref(null)
const createLoading = ref(false)
const createForm = reactive({ name: '', description: '', visibility: 'private', initialize_with_readme: true })
const createRules = { name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }] }

let debounceTimer = null
const debouncedFetch = () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => { page.value = 1; fetchData() }, 300)
}

const visibilityType = (v) => {
  if (v === 'public') return 'success'
  if (v === 'internal') return 'warning'
  return 'info'
}
const visibilityLabel = (v) => {
  if (v === 'public') return '公开'
  if (v === 'internal') return '内部'
  return '私有'
}

const fetchData = async () => {
  loading.value = true
  try {
    const params = { page: page.value }
    if (searchText.value) params.search = searchText.value
    const res = await gitlabProjectApi.list(params)
    projects.value = res.data.results
    total.value = res.data.count || 0
  } finally {
    loading.value = false
  }
}

const handleCreate = async () => {
  await createFormRef.value.validate()
  createLoading.value = true
  try {
    await gitlabProjectApi.create({ ...createForm })
    ElMessage.success('项目创建成功')
    showCreateDialog.value = false
    Object.assign(createForm, { name: '', description: '', visibility: 'private', initialize_with_readme: true })
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  } finally {
    createLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除项目 "${row.path_with_namespace}" ？此操作不可恢复！`, '危险操作', { type: 'error' })
    .then(async () => {
      await gitlabProjectApi.remove(row.id)
      ElMessage.success('项目已删除')
      fetchData()
    }).catch(() => {})
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrapper { min-height: 100%; }
.project-avatar {
  width: 32px; height: 32px; border-radius: 6px;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  display: flex; align-items: center; justify-content: center;
  color: #fff; font-weight: bold; font-size: 14px; flex-shrink: 0;
}
.project-link {
  color: #00F0FF; text-decoration: none; font-weight: 600;
}
.project-link:hover { text-decoration: underline; }
.project-desc {
  font-size: 12px; color: #888; margin-top: 2px;
  max-width: 400px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
</style>
