<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { NCard, NButton, NForm, NFormItem, NInput, NInputNumber, useMessage } from 'naive-ui'
import { useApi } from '../composables/useApi'
import ConfirmDialog from './ConfirmDialog.vue'

const { apiCall } = useApi()
const message = useMessage()

const settings = ref({
  dashboard_port: 8443,
  email: 'admin@example.com',
  password: '123456',
  org: 'org',
  nvflare_path: '',
  python_exe: '/usr/bin/python3',
  poc_workspace: '/tmp/nvflare/poc',
  job_storage_dir: '/tmp/nvflare/jobs-storage',
})
const showConfirm = ref(false)

async function loadSettings() {
  const data = await apiCall<any>('GET', '/settings')
  if (data.status === 'ok' && data.settings) {
    const s = data.settings
    const cred = (s.credential || 'admin@example.com:123456:org').split(':')
    settings.value = {
      dashboard_port: s.dashboard_port || 8443,
      email: cred[0] || '',
      password: cred[1] || '',
      org: cred[2] || '',
      nvflare_path: s.nvflare_path || '',
      python_exe: s.python_exe || '/usr/bin/python3',
      poc_workspace: s.poc_workspace || '/tmp/nvflare/poc',
      job_storage_dir: s.job_storage_dir || '/tmp/nvflare/jobs-storage',
    }
  }
}

function promptSave() {
  showConfirm.value = true
}

async function doSave() {
  const credential = `${settings.value.email}:${settings.value.password}:${settings.value.org}`
  const result = await apiCall<any>('POST', '/settings', {
    dashboard_port: settings.value.dashboard_port,
    credential,
    nvflare_path: settings.value.nvflare_path,
    python_exe: settings.value.python_exe,
    poc_workspace: settings.value.poc_workspace,
    job_storage_dir: settings.value.job_storage_dir,
  })
  if (result.status === 'ok') {
    message.success('设置已保存')
  } else {
    message.error(result.message || '保存失败')
  }
  showConfirm.value = false
}

onMounted(loadSettings)
</script>

<template>
  <NCard title="系统设置" class="card">
    <NForm label-placement="left" label-width="160px" class="max-w-600px">
      <NFormItem label="Dashboard 端口">
        <NInputNumber v-model:value="settings.dashboard_port" :min="1" :max="65535" class="w-120px" />
      </NFormItem>
      <NFormItem label="登录邮箱">
        <NInput v-model:value="settings.email" type="email" placeholder="admin@example.com" />
      </NFormItem>
      <NFormItem label="登录密码">
        <NInput v-model:value="settings.password" type="password" show-password-on="click" placeholder="123456" />
      </NFormItem>
      <NFormItem label="组织">
        <NInput v-model:value="settings.org" placeholder="org" class="w-120px" />
      </NFormItem>
      <NFormItem label="NVFlare 源码路径">
        <NInput v-model:value="settings.nvflare_path" placeholder="/path/to/nvflare" />
      </NFormItem>
      <NFormItem label="Python 可执行文件">
        <NInput v-model:value="settings.python_exe" placeholder="/usr/bin/python3" />
      </NFormItem>
      <NFormItem label="POC 工作区">
        <NInput v-model:value="settings.poc_workspace" placeholder="/tmp/nvflare/poc" />
      </NFormItem>
      <NFormItem label="Job 存储目录">
        <NInput v-model:value="settings.job_storage_dir" placeholder="/tmp/nvflare/jobs-storage" />
      </NFormItem>
      <NFormItem>
        <NButton type="primary" @click="promptSave">保存设置</NButton>
      </NFormItem>
    </NForm>

    <ConfirmDialog
      v-model:show="showConfirm"
      message="确定要保存设置吗？修改凭证后需要重启 Dashboard 才能生效。"
      @confirm="doSave"
    />
  </NCard>
</template>
