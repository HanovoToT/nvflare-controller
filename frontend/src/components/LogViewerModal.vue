<script setup lang="ts">
import { ref, watch } from 'vue'
import { NModal, NButton, NSpace, NSpin, useMessage } from 'naive-ui'
import { useApi } from '../composables/useApi'

const props = defineProps<{
  show: boolean
  jobId: string
}>()

const emit = defineEmits<{
  'update:show': [boolean]
}>()

const { apiCall } = useApi()
const message = useMessage()
const logContent = ref('')
const loading = ref(false)

watch(() => props.show, async (val) => {
  if (val && props.jobId) {
    loading.value = true
    const result = await apiCall<any>('GET', `/jobs/${props.jobId}/log`)
    logContent.value = result.log || '无日志'
    loading.value = false
  }
})

function copyLog() {
  navigator.clipboard.writeText(logContent.value).then(() => {
    message.success('已复制到剪贴板')
  }).catch(() => {
    message.error('复制失败')
  })
}

function close() {
  emit('update:show', false)
}
</script>

<template>
  <NModal :show="show" @mask-click="close" class="max-w-800px">
    <div class="bg-white dark:bg-[#16213e] rounded-lg overflow-hidden">
      <div class="flex items-center justify-between px-5 py-3 border-b border-gray-200 dark:border-gray-700">
        <h3 class="text-base font-semibold m-0">任务日志 — {{ jobId.substring(0, 8) }}...</h3>
        <NButton text @click="close">✕</NButton>
      </div>
      <NSpin :show="loading">
        <pre class="bg-[#1e1e1e] text-[#d4d4d4] p-5 m-0 font-mono text-xs max-h-60vh overflow-auto whitespace-pre-wrap">{{ logContent }}</pre>
      </NSpin>
      <div class="flex justify-end gap-2 px-5 py-3 border-t border-gray-200 dark:border-gray-700">
        <NButton size="small" @click="copyLog">复制</NButton>
        <NButton size="small" @click="close">关闭</NButton>
      </div>
    </div>
  </NModal>
</template>
