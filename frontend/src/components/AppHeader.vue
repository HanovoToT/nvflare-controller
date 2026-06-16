<script setup lang="ts">
import { NButton, NTooltip } from 'naive-ui'
import { SunnyOutline, MoonOutline } from '@vicons/ionicons5'

defineProps<{
  connectionStatus: string
  isDark: boolean
}>()

defineEmits<{
  toggleTheme: []
}>()

const statusColor: Record<string, string> = {
  connected: '#4caf50',
  reconnecting: '#ffb300',
  disconnected: '#f44336',
}

const statusLabel: Record<string, string> = {
  connected: '实时连接',
  reconnecting: '重连中…',
  disconnected: '未连接',
}
</script>

<template>
  <div class="bg-gradient-to-r from-[#76b900] to-[#007a33] text-white py-5 px-8 rounded-lg mb-5 flex items-center justify-between">
    <div>
      <h1 class="text-2xl font-bold m-0 mb-1">NVFlare Controller</h1>
      <p class="text-sm opacity-90 m-0">NVFlare Dashboard / POC / Server / Client 管理控制台</p>
    </div>
    <div class="flex items-center gap-3">
      <NTooltip>
        <template #trigger>
          <div class="flex items-center gap-1.5 text-sm">
            <span
              class="inline-block w-2 h-2 rounded-full"
              :style="{ backgroundColor: statusColor[connectionStatus] || statusColor.disconnected }"
            />
            <span class="text-white/80">{{ statusLabel[connectionStatus] || '未连接' }}</span>
          </div>
        </template>
        {{ statusLabel[connectionStatus] }}
      </NTooltip>
      <NButton text @click="$emit('toggleTheme')" class="text-white!">
        <template #icon>
          <SunnyOutline v-if="isDark" />
          <MoonOutline v-else />
        </template>
      </NButton>
    </div>
  </div>
</template>
