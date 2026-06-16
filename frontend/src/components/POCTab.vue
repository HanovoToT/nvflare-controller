<script setup lang="ts">
import { h, ref, inject, onMounted, type Ref } from 'vue'
import {
  NCard, NButton, NSpace, NGi, NGrid, NStatistic,
  NInput, NInputNumber, NDataTable, useMessage, type DataTableColumn,
} from 'naive-ui'
import { useApi } from '../composables/useApi'
import StatusBadge from './StatusBadge.vue'

const { apiCall } = useApi()
const message = useMessage()
const pocStatus = inject<Ref<{ server: any; clients: any[] }>>('pocStatus')!

const loading = ref(false)
const newClientName = ref('')
const startNCount = ref(2)

async function loadStatus() {
  const data = await apiCall<any>('GET', '/poc/status')
  if (data.status === 'ok') pocStatus.value = data.poc_status
}

async function preparePoc() {
  loading.value = true
  const result = await apiCall<any>('POST', '/poc/prepare', { num_clients: 2 })
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 2000)
  loading.value = false
}

async function startPoc() {
  loading.value = true
  const result = await apiCall<any>('POST', '/poc/start')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 2000)
  loading.value = false
}

async function stopPoc() {
  loading.value = true
  const result = await apiCall<any>('POST', '/poc/stop')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 2000)
  loading.value = false
}

async function startServer() {
  const result = await apiCall<any>('POST', '/poc/server/start')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 2000)
}

async function stopServer() {
  const result = await apiCall<any>('POST', '/poc/server/stop')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 1000)
}

async function addClient() {
  if (!newClientName.value.trim()) { message.error('请输入客户端名称'); return }
  const result = await apiCall<any>('POST', '/poc/clients', { name: newClientName.value.trim(), org: 'nvidia' })
  if (result.status === 'ok') {
    message.success(result.message)
    newClientName.value = ''
    setTimeout(loadStatus, 2000)
  } else {
    message.error(result.message)
  }
}

async function startClient(name: string) {
  const result = await apiCall<any>('POST', `/poc/clients/${encodeURIComponent(name)}/start`)
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 1500)
}

async function stopClient(name: string) {
  const result = await apiCall<any>('POST', `/poc/clients/${encodeURIComponent(name)}/stop`)
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 1000)
}

async function startClientsN() {
  const result = await apiCall<any>('POST', '/poc/clients/start-n', { count: startNCount.value })
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 2000)
}

async function stopAllClients() {
  const result = await apiCall<any>('POST', '/poc/clients/stop-all')
  if (result.status === 'ok') message.success(result.message)
  else message.error(result.message)
  setTimeout(loadStatus, 1000)
}

const clientColumns: DataTableColumn[] = [
  { title: '名称', key: 'name' },
  {
    title: '状态', key: 'running',
    render(row: any) { return h(StatusBadge, { running: row.running }) }
  },
  { title: 'PID', key: 'pid', render(row: any) { return row.pid || '-' } },
  { title: '创建时间', key: 'created', render(row: any) { return row.created || '-' } },
  {
    title: '操作', key: 'actions',
    render(row: any) {
      return row.running
        ? h(NButton, { size: 'tiny', type: 'error', onClick: () => stopClient(row.name) }, { default: () => '停止' })
        : h(NButton, { size: 'tiny', type: 'primary', onClick: () => startClient(row.name) }, { default: () => '启动' })
    }
  },
]

onMounted(loadStatus)
</script>

<template>
  <div>
    <!-- POC Environment -->
    <NCard title="POC 环境" class="card">
      <NGrid cols="3" x-gap="16" responsive="screen">
        <NGi>
          <NStatistic label="Server 状态">
            <StatusBadge :running="pocStatus.server.running" />
          </NStatistic>
        </NGi>
        <NGi>
          <NStatistic label="Client 数量">
            <span class="text-xl font-semibold">{{ pocStatus.clients.length }}</span>
          </NStatistic>
        </NGi>
        <NGi>
          <NStatistic label="运行中的 Client">
            <span class="text-xl font-semibold">{{ pocStatus.clients.filter((c: any) => c.running).length }}</span>
          </NStatistic>
        </NGi>
      </NGrid>
      <template #action>
        <NSpace class="mt-4">
          <NButton type="primary" @click="preparePoc" :loading="loading">准备环境 (2 Clients)</NButton>
          <NButton @click="startPoc" :loading="loading">启动 POC</NButton>
          <NButton type="error" @click="stopPoc" :loading="loading">停止 POC</NButton>
        </NSpace>
      </template>
    </NCard>

    <!-- Server Management -->
    <NCard title="Server 管理" class="card">
      <template #action>
        <NSpace>
          <NButton type="primary" @click="startServer">启动 Server</NButton>
          <NButton type="error" @click="stopServer">停止 Server</NButton>
        </NSpace>
      </template>
    </NCard>

    <!-- Client Management -->
    <NCard title="客户端管理" class="card">
      <div class="flex flex-wrap gap-4 mb-4">
        <div class="flex items-center gap-2">
          <span class="text-sm font-semibold">启动 N 个最新 Client:</span>
          <NInputNumber v-model:value="startNCount" :min="1" :max="20" class="w-80px" />
          <NButton type="primary" size="small" @click="startClientsN">启动</NButton>
          <NButton type="error" size="small" @click="stopAllClients">停止全部</NButton>
        </div>
      </div>
      <div class="flex items-center gap-2 mb-4">
        <NInput v-model:value="newClientName" placeholder="客户端名称" class="max-w-150px" clearable />
        <span class="text-sm text-gray-500">组织: nvidia</span>
        <NButton type="primary" size="small" @click="addClient">添加</NButton>
      </div>

      <NDataTable
        :columns="clientColumns"
        :data="pocStatus.clients"
        :bordered="false"
        size="small"
        :empty-text="'暂无客户端'"
      />
    </NCard>
  </div>
</template>
