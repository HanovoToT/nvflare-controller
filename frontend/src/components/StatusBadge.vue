<script setup lang="ts">
import { NTag } from 'naive-ui'

defineProps<{
  running: boolean
  label?: string
}>()
</script>

<template>
  <NTag :type="running ? 'success' : 'error'" round size="small">
    {{ label || (running ? '运行中' : '已停止') }}
  </NTag>
</template>
