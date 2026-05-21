import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

/**
 * 通用 CRUD 表格 composable
 * @param {object} api - createCrudApi 返回的对象
 * @param {object} options
 * @param {string} options.itemLabel - 资源名称，用于提示信息（如 '用户'）
 * @param {string} options.labelField - 行数据中用于展示名称的字段（默认 'name'）
 * @param {function} options.extraParams - 返回额外查询参数的函数
 */
export function useCrudTable(api, options = {}) {
  const {
    itemLabel = '项',
    labelField = 'name',
    extraParams = () => ({}),
  } = options

  const tableData = ref([])
  const total = ref(0)
  const page = ref(1)
  const searchText = ref('')
  const dialogVisible = ref(false)
  const isEdit = ref(false)
  const editId = ref(null)
  const formRef = ref(null)
  const submitLoading = ref(false)
  const selectedRows = ref([])

  const onSelectionChange = (rows) => {
    selectedRows.value = rows
  }

  const fetchData = async () => {
    const params = { page: page.value, search: searchText.value, ...extraParams() }
    Object.keys(params).forEach(k => {
      if (params[k] === '' || params[k] == null) delete params[k]
    })
    const res = await api.list(params)
    tableData.value = res.data.results
    total.value = res.data.count
  }

  const openDialog = (row) => {
    isEdit.value = !!row
    editId.value = row?.id || null
    dialogVisible.value = true
  }

  const handleSubmit = async (form, submitOptions = {}) => {
    const { transformData } = submitOptions
    await formRef.value.validate()
    submitLoading.value = true
    try {
      const data = transformData ? transformData({ ...form }) : { ...form }
      if (isEdit.value) {
        await api.update(editId.value, data)
      } else {
        await api.create(data)
      }
      ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
      dialogVisible.value = false
      fetchData()
    } finally {
      submitLoading.value = false
    }
  }

  const handleDelete = (row) => {
    const label = row[labelField] || row.name || row.id
    ElMessageBox.confirm(`确定删除${itemLabel} "${label}" ?`, '确认删除', { type: 'warning' })
      .then(async () => {
        await api.remove(row.id)
        ElMessage.success('删除成功')
        fetchData()
      }).catch(() => {})
  }

  const handleBatchDelete = () => {
    const count = selectedRows.value.length
    ElMessageBox.confirm(`确定删除选中的 ${count} 个${itemLabel}？`, '批量删除', { type: 'warning' })
      .then(async () => {
        await api.batchDelete(selectedRows.value.map(r => r.id))
        ElMessage.success(`成功删除 ${count} 个${itemLabel}`)
        selectedRows.value = []
        fetchData()
      }).catch(() => {})
  }

  return {
    tableData, total, page, searchText,
    dialogVisible, isEdit, editId,
    formRef, submitLoading,
    selectedRows, onSelectionChange,
    fetchData, openDialog, handleSubmit, handleDelete, handleBatchDelete,
  }
}
