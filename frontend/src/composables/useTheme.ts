import { ref, watchEffect } from 'vue'

const STORAGE_KEY = 'nvflare-theme'

export function useTheme() {
  const isDark = ref(localStorage.getItem(STORAGE_KEY) === 'dark')

  watchEffect(() => {
    document.documentElement.classList.toggle('dark', isDark.value)
    localStorage.setItem(STORAGE_KEY, isDark.value ? 'dark' : 'light')
  })

  // Respect system preference on first visit
  if (!localStorage.getItem(STORAGE_KEY)) {
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    isDark.value = prefersDark
  }

  function toggle() {
    isDark.value = !isDark.value
  }

  return { isDark, toggle }
}
