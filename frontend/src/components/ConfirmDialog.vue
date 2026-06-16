<script setup lang="ts">
import { NModal, NButton, NSpace } from 'naive-ui'

defineProps<{
  show: boolean
  message: string
}>()

const emit = defineEmits<{
  'update:show': [boolean]
  confirm: []
}>()

function onConfirm() {
  emit('confirm')
  emit('update:show', false)
}

function onCancel() {
  emit('update:show', false)
}
</script>

<template>
  <NModal :show="show" @mask-click="onCancel" class="max-w-420px">
    <div class="bg-white dark:bg-[#16213e] rounded-lg p-6">
      <p class="text-base mb-5">{{ message }}</p>
      <div class="flex justify-end gap-2">
        <NButton @click="onCancel">取消</NButton>
        <NButton type="primary" @click="onConfirm">确定</NButton>
      </div>
    </div>
  </NModal>
</template>
