import { defineConfig, presetWind } from 'unocss'

export default defineConfig({
  presets: [presetWind()],
  shortcuts: {
    'btn-primary': 'bg-[#76b900] text-white px-4 py-2 rounded cursor-pointer border-none text-sm hover:bg-[#669900] disabled:bg-gray-300 disabled:cursor-not-allowed',
    'btn-danger': 'bg-[#dc3545] text-white px-4 py-2 rounded cursor-pointer border-none text-sm hover:bg-[#c82333] disabled:bg-gray-300 disabled:cursor-not-allowed',
    'card': 'bg-white dark:bg-[#16213e] rounded-lg p-6 mb-5 shadow-sm',
    'card-title': 'text-lg font-semibold mb-4 pb-2 border-b-2 border-[#76b900]',
  },
  theme: {
    colors: {
      primary: '#76b900',
      'primary-hover': '#669900',
      success: '#28a745',
      error: '#dc3545',
    },
  },
})
