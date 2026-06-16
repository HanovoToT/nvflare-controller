import { createApp } from 'vue'
import naive from 'naive-ui'
import { zhCN, dateZhCN } from 'naive-ui'
import App from './App.vue'
import 'virtual:uno.css'

const app = createApp(App)
app.use(naive)
app.mount('#app')
