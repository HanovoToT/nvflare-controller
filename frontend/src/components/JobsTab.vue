<script setup lang="ts">
import { ref, onMounted, h } from 'vue'
import {
  NCard, NButton, NSpace, NDataTable, NUpload, NTag, useMessage, NCheckbox,
  type DataTableColumn, type UploadFileInfo,
} from 'naive-ui'
import { useApi } from '../composables/useApi'
import LogViewerModal from './LogViewerModal.vue'
import ConfirmDialog from './ConfirmDialog.vue'

const { apiCall, uploadFile } = useApi()
const message = useMessage()

const jobs = ref<any[]>([])
const selectedJobIds = ref<Set<string>>(new Set())
const selectedJobFile = ref<File | null>(null)
const submitting = ref(false)
const showLog = ref(false)
const logJobId = ref('')
const showConfirm = ref(false)
const confirmMessage = ref('')

async function refreshJobs() {
  const data = await apiCall<any>('GET', '/jobs')
  if (data.status === 'ok') {
    jobs.value = (data.jobs || []).sort(
      (a: any, b: any) => new Date(b.submit_time || 0).getTime() - new Date(a.submit_time || 0).getTime()
    )
  }
}

function handleFileChange(options: { file: UploadFileInfo; fileList: UploadFileInfo[] }) {
  if (options.file.file) {
    selectedJobFile.value = options.file.file
  }
}

async function submitJob() {
  if (!selectedJobFile.value) return
  submitting.value = true
  const formData = new FormData()
  formData.append('job', selectedJobFile.value)
  const result = await uploadFile('/jobs', formData)
  if (result.status === 'ok') {
    message.success('任务提交成功')
    selectedJobFile.value = null
    refreshJobs()
  }
  submitting.value = false
}

function toggleSelectAll(checked: boolean) {
  if (checked) {
    jobs.value.forEach(j => selectedJobIds.value.add(j.job_id))
  } else {
    selectedJobIds.value.clear()
  }
}

function toggleJob(jobId: string) {
  if (selectedJobIds.value.has(jobId)) {
    selectedJobIds.value.delete(jobId)
  } else {
    selectedJobIds.value.add(jobId)
  }
}

async function deleteSelected() {
  if (selectedJobIds.value.size === 0) {
    message.error('请先选择要删除的任务')
    return
  }
  confirmMessage.value = `确定要删除 ${selectedJobIds.value.size} 个任务吗？此操作不可恢复。`
  showConfirm.value = true
}

async function doDelete() {
  const ids = Array.from(selectedJobIds.value)
  const result = await apiCall<any>('POST', '/jobs/batch-delete', { job_ids: ids })
  if (result.status === 'ok') {
    message.success('删除成功')
    selectedJobIds.value.clear()
    refreshJobs()
  }
}

function viewLog(jobId: string) {
  logJobId.value = jobId
  showLog.value = true
}

function exportResult(jobId: string) {
  window.open(`/api/v1/jobs/${jobId}/result`, '_blank')
}

function formatStatus(status: string) {
  if (!status) return h(NTag, { type: 'default', size: 'small' }, { default: () => '未知' })
  const s = status.toUpperCase()
  if (s.includes('FINISHED') && s.includes('COMPLETED')) {
    return h(NTag, { type: 'success', size: 'small' }, { default: () => '✓ 完成' })
  }
  if (s.includes('FINISHED') && (s.includes('FAILED') || s.includes('ERROR'))) {
    return h(NTag, { type: 'error', size: 'small' }, { default: () => '✗ 失败' })
  }
  if (s.includes('RUNNING') || s.includes('EXECUTING')) {
    return h(NTag, { type: 'info', size: 'small' }, { default: () => '⟳ 运行中' })
  }
  if (s.includes('ABORT') || s.includes('STOPPED')) {
    return h(NTag, { type: 'warning', size: 'small' }, { default: () => '■ 已停止' })
  }
  return h(NTag, { size: 'small' }, { default: () => status })
}

function formatTime(timeStr: string) {
  if (!timeStr) return '-'
  try {
    return new Date(timeStr).toLocaleString('zh-CN', {
      month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
    })
  } catch { return timeStr }
}

const columns: DataTableColumn[] = [
  {
    title: '', key: 'select', width: 40,
    render(row: any) {
      return h(NCheckbox, {
        checked: selectedJobIds.value.has(row.job_id),
        onUpdateChecked: () => toggleJob(row.job_id),
      })
    },
  },
  {
    title: '任务ID', key: 'job_id',
    render(row) { return row.job_id?.substring(0, 8) + '...' || '-' },
  },
  { title: '名称', key: 'name' },
  { title: '状态', key: 'status', render(row) { return formatStatus(row.status) } },
  { title: '提交时间', key: 'submit_time', render(row) { return formatTime(row.submit_time) } },
  {
    title: '操作', key: 'actions',
    render(row: any) {
      return h(NSpace, { size: 'small' }, {
        default: () => [
          row.status?.toUpperCase().includes('COMPLETED')
            ? h(NButton, { size: 'tiny', onClick: () => exportResult(row.job_id) }, { default: () => '导出' })
            : null,
          h(NButton, { size: 'tiny', onClick: () => viewLog(row.job_id) }, { default: () => '日志' }),
        ],
      })
    },
  },
]

onMounted(refreshJobs)
</script>

<template>
  <div>
    <!-- Submit Job -->
    <NCard title="提交任务" class="card">
      <div class="flex items-center gap-3">
        <NUpload
          accept=".zip"
          :max="1"
          @change="handleFileChange"
          :show-file-list="false"
        >
          <NButton>选择 Job ZIP 文件</NButton>
        </NUpload>
        <span v-if="selectedJobFile" class="text-sm text-gray-600">{{ selectedJobFile.name }}</span>
        <NButton type="primary" :disabled="!selectedJobFile" :loading="submitting" @click="submitJob">
          提交
        </NButton>
      </div>
    </NCard>

    <!-- Job List -->
    <NCard title="任务列表" class="card">
      <template #action>
        <NSpace class="mb-4">
          <NButton @click="refreshJobs">刷新</NButton>
          <NButton type="error" @click="deleteSelected">删除选中</NButton>
          <span v-if="selectedJobIds.size > 0" class="text-sm text-gray-500">
            已选中 {{ selectedJobIds.size }} 个
          </span>
        </NSpace>
      </template>
      <NCheckbox
        :checked="selectedJobIds.size === jobs.length && jobs.length > 0"
        @update:checked="toggleSelectAll"
        class="mb-2"
      >
        全选
      </NCheckbox>
      <NDataTable
        :columns="columns"
        :data="jobs"
        :bordered="false"
        size="small"
        :empty-text="'暂无任务'"
      />
    </NCard>

    <!-- Log Modal -->
    <LogViewerModal v-model:show="showLog" :job-id="logJobId" />

    <!-- Confirm Dialog -->
    <ConfirmDialog v-model:show="showConfirm" :message="confirmMessage" @confirm="doDelete" />
  </div>
</template>
