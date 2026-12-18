// ═══════════════════════════════════════════════════════════
//  vite.config.js  —  إعدادات Vite للواجهة الأمامية
//  -----------------------------------------------------------
//  الوظائف:
//    ① تفعيل دعم Vue 3 في ملفات .vue
//    ② تشغيل dev server على منفذ 5173
//    ③ توجيه كل طلبات /api إلى FastAPI على 127.0.0.1:8766
//       (proxy) — حتى لا نحتاج CORS في التطوير
//    ④ ضبط إعدادات البناء النهائي (dist/)
// ═══════════════════════════════════════════════════════════

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// ─── إعدادات FastAPI (يجب أن تطابق map_server/launcher.py) ───
const BACKEND_HOST = '127.0.0.1'
const BACKEND_PORT = 8766
const BACKEND_URL = `http://${BACKEND_HOST}:${BACKEND_PORT}`

// ─── إعدادات Vite ───
export default defineConfig({
  // تفعيل دعم Vue 3
  plugins: [vue()],

  // ─── إعدادات dev server ───
  server: {
    port: 5173,
    strictPort: false,        // إن كان 5173 مشغولًا، ابحث عن منفذ آخر
    open: false,              // لا تفتح المتصفح تلقائيًا (نحن نفتحه)
    host: '127.0.0.1',

    // ─── Proxy: كل طلب /api → FastAPI ───
    proxy: {
      '/api': {
        target: BACKEND_URL,
        changeOrigin: true,
        // لا نُعيد كتابة المسار — /api/persons يبقى كما هو
        // (FastAPI يخدم /api/persons مباشرة)
      },
    },

    // ─── HMR (Hot Module Replacement) ───
    hmr: {
      overlay: true,          // إظهار الأخطاء كطبقة حمراء فوق الصفحة
    },
  },

  // ─── إعدادات البناء (npm run build) ───
  build: {
    outDir: 'dist',
    emptyOutDir: true,        // امسح dist/ قبل كل بناء
    sourcemap: false,         // لا نُنتج sourcemaps في الإنتاج (حجم أصغر)
    minify: 'esbuild',        // minification سريع (الافتراضي في Vite 5)
    target: 'es2020',         // دعم Chrome/Edge/Firefox الحديثة

    // فصل الحزم الكبيرة في ملفات منفصلة (لتحسين التخزين المؤقت)
    rollupOptions: {
      output: {
        manualChunks: {
          'vue-vendor': ['vue', 'pinia'],
          'map-vendor': ['maplibre-gl'],
        },
      },
    },

    // حدود تحذير الحجم (KB)
    chunkSizeWarningLimit: 800,
  },

  // ─── إعدادات preview (npm run preview) ───
  preview: {
    port: 5173,
    strictPort: false,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: BACKEND_URL,
        changeOrigin: true,
      },
    },
  },
})
