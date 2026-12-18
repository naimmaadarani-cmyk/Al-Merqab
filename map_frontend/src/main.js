// ═══════════════════════════════════════════════════════════
//  main.js  —  نقطة دخول تطبيق Vue
//  -----------------------------------------------------------
//  الوظائف:
//    ① إنشاء تطبيق Vue من المكوّن الجذري App.vue
//    ② تفعيل Pinia لإدارة الحالة
//    ③ استيراد ملف الأنماط العام style.css
//    ④ تحميل التطبيق في عنصر <div id="app"> في index.html
// ═══════════════════════════════════════════════════════════

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import './style.css'


// ─── إنشاء التطبيق ───
const app = createApp(App)


// ─── تفعيل Pinia (إدارة الحالة) ───
// يجب أن يكون قبل mount() حتى تكون المخازن جاهزة
const pinia = createPinia()
app.use(pinia)


// ─── تحميل التطبيق في DOM ───
// يبحث عن <div id="app"> في index.html ويبني فيه
app.mount('#app')


// ─── رسالة تشخيصية في وضع التطوير ───
if (import.meta.env.DEV) {
  console.log(
    '%c🗺️ Family Map Frontend',
    'color:#10B981; font-weight:bold; font-size:14px;'
  )
  console.log(
    `%c${import.meta.env.MODE} mode`,
    'color:#64748B; font-size:11px;'
  )
  console.log(
    `%cAPI: /api (proxied via Vite → http://127.0.0.1:8766)`,
    'color:#64748B; font-size:11px;'
  )
}
