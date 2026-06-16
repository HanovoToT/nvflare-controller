<script setup lang="ts">
import { ref, provide, onMounted, onUnmounted, watch, computed } from 'vue'
import {
  NConfigProvider,
  NMessageProvider,
  NDialogProvider,
  NNotificationProvider,
  darkTheme,
  zhCN,
  dateZhCN,
} from 'naive-ui'
import { useSSE } from './composables/useSSE'
import { useTheme } from './composables/useTheme'
import AppHeader from './components/AppHeader.vue'
import NavTabs from './components/NavTabs.vue'
import DashboardTab from './components/DashboardTab.vue'
import POCTab from './components/POCTab.vue'
import JobsTab from './components/JobsTab.vue'
import SettingsTab from './components/SettingsTab.vue'

const { connectionStatus, onEvent } = useSSE()
const { isDark, toggle: toggleTheme } = useTheme()

const activeTab = ref(localStorage.getItem('activeTab') || 'dashboard')

function onTabChange(tab: string) {
  activeTab.value = tab
  localStorage.setItem('activeTab', tab)
}

// SSE state broadcasts
const dashboardStatus = ref<{ running: boolean; pid: number | null }>({ running: false, pid: null })
const pocStatus = ref<{ server: any; clients: any[] }>({ server: { running: false, pid: null }, clients: [] })

onEvent('dashboard_status', (data: any) => {
  dashboardStatus.value = data
})

onEvent('poc_status', (data: any) => {
  pocStatus.value = data
})

provide('dashboardStatus', dashboardStatus)
provide('pocStatus', pocStatus)
provide('sseConnected', computed(() => connectionStatus.value === 'connected'))
</script>

<template>
  <NConfigProvider :theme="isDark ? darkTheme : null" :locale="zhCN" :date-locale="dateZhCN">
    <NNotificationProvider>
      <NMessageProvider>
        <NDialogProvider>
          <div class="min-h-screen">
            <AppHeader
              :connection-status="connectionStatus"
              :is-dark="isDark"
              @toggle-theme="toggleTheme"
            />
            <div class="max-w-1200px mx-auto px-5 py-5">
              <NavTabs :active-tab="activeTab" @update:active-tab="onTabChange" />
              <DashboardTab v-if="activeTab === 'dashboard'" />
              <POCTab v-if="activeTab === 'poc'" />
              <JobsTab v-if="activeTab === 'jobs'" />
              <SettingsTab v-if="activeTab === 'settings'" />
            </div>
          </div>
        </NDialogProvider>
      </NMessageProvider>
    </NNotificationProvider>
  </NConfigProvider>
</template>
