<script setup lang="ts">
import { ref, inject, onMounted, type Ref, type ComputedRef } from 'vue'
import { NCard, NButton, NSpace, NGi, NGrid, NStatistic, NSpin, useMessage } from 'naive-ui'
import { useApi } from '../composables/useApi'
import StatusBadge from './StatusBadge.vue'

const { apiCall } = useApi()
const message = useMessage()
const dashboardStatus = inject<Ref<{ running: boolean; pid: number | null }>>('dashboardStatus')!
const sseConnected = inject<ComputedRef<boolean>>('sseConnected', () => ({ value: false }) as any)

const loading = ref(false)
const dashboardPort = ref(8443)

async function loadStatus() {
  const data = await apiCall<any>('GET', '/status')
  if (data.status === 'ok') {
    dashboardStatus.value = data.dashboard
    dashboardPort.value = data.config?.dashboard_port || 8443
  }
}

async function startDashboard() {
  loading.value = true
  const result = await apiCall<any>('POST', '/dashboard/start')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  await loadStatus()
  loading.value = false
}

async function stopDashboard() {
  loading.value = true
  const result = await apiCall<any>('POST', '/dashboard/stop')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  await loadStatus()
  loading.value = false
}

onMounted(loadStatus)
</script>

<template>
  <NCard title="Dashboard 管理" class="card">
    <template #header-extra>
      <span class="text-xs text-gray-400">{{ sseConnected ? 'SSE 实时' : '轮询模式' }}</span>
    </template>
    <NGrid cols="3" x-gap="16" responsive="screen">
      <NGi>
        <NStatistic label="状态">
          <StatusBadge :running="dashboardStatus.running" />
        </NStatistic>
      </NGi>
      <NGi>
        <NStatistic label="PID">
          <span class="text-xl font-semibold">{{ dashboardStatus.pid || '-' }}</span>
        </NStatistic>
      </NGi>
      <NGi>
        <NStatistic label="端口">
          <span class="text-xl font-semibold">{{ dashboardPort }}</span>
        </NStatistic>
      </NGi>
    </NGrid>
    <template #action>
      <NSpace class="mt-4">
        <NButton type="primary" @click="startDashboard" :loading="loading">启动 Dashboard</NButton>
        <NButton type="error" @click="stopDashboard" :loading="loading">停止 Dashboard</NButton>
        <NButton @click="loadStatus">刷新状态</NButton>
      </NSpace>
    </template>
  </NCard>
</template>
