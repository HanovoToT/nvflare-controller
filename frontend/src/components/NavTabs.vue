<script setup lang="ts">
import { NTabs, NTabPane } from 'naive-ui'

defineProps<{
  activeTab: string
}>()

const emit = defineEmits<{
  'update:activeTab': [tab: string]
}>()

const tabs = [
  { key: 'dashboard', label: 'Dashboard 管理' },
  { key: 'poc', label: 'POC 环境' },
  { key: 'jobs', label: '任务管理' },
  { key: 'settings', label: '设置' },
]
</script>

<template>
  <NTabs
    type="line"
    animated
    :value="activeTab"
    @update:value="emit('update:activeTab', $event)"
    class="mb-5"
  >
    <NTabPane v-for="tab in tabs" :key="tab.key" :name="tab.key" :tab="tab.label" />
  </NTabs>
</template>
