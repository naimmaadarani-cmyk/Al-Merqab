<!-- ═══════════════════════════════════════════════════════════
     App.vue  —  المكوّن الجذري للتطبيق
     -----------------------------------------------------------
     الوظائف:
       ① يعرض الشريط العلوي (شعار + عنوان + عدّاد المواقع)
       ② يجمّع المكونات الثلاثة الرئيسية:
           - Sidebar       (قائمة الأشخاص + فلتر المجموعات)
           - MapView       (خريطة MapLibre GL)
           - LocationForm  (نموذج إضافة/تعديل موقع)
       ③ يحمّل البيانات الأولية عند البدء
       ④ يعرض شاشة تحميل / رسالة خطأ عامة عند اللزوم
     ═══════════════════════════════════════════════════════════ -->

<script setup>
import { onMounted, computed } from 'vue'
import { useMapStore } from './stores'

import Sidebar from './components/Sidebar.vue'
import MapView from './components/MapView.vue'
import LocationForm from './components/LocationForm.vue'

// ─── الـ store المركزي ───
const store = useMapStore()

// ─── إحصائيات مختصرة للشريط العلوي ───
const statsLabel = computed(() => {
  const locs = store.locations.length
  const persons = store.persons.length
  const groups = store.groups.length
  return `📍 ${locs} موقع  •  👥 ${persons} شخص  •  🎯 ${groups} مجموعة`
})

// ─── عند البدء: حمّل كل البيانات ───
onMounted(() => {
  store.loadAll()
})
</script>

<template>
  <div class="h-full flex flex-col bg-slate-100">

    <!-- ═══ الشريط العلوي ═══ -->
    <header
      class="flex items-center justify-between
             bg-gradient-to-l from-emerald-800 to-emerald-600
             text-white px-6 py-3 shadow-md z-10 flex-shrink-0"
    >
      <!-- الشعار + العنوان -->
      <div class="flex items-center gap-3">
        <span class="text-3xl select-none" aria-hidden="true">🌳</span>
        <div class="leading-tight">
          <h1 class="text-lg font-bold">جذور</h1>
          <p class="text-xs opacity-80">خريطة العناوين العائلية</p>
        </div>
      </div>

      <!-- عدّاد المواقع -->
      <div
        class="text-sm bg-white/15 px-4 py-1.5 rounded-lg
               border border-white/20 select-none"
      >
        {{ statsLabel }}
      </div>
    </header>

    <!-- ═══ المحتوى الرئيسي ═══ -->
    <main class="flex-1 flex overflow-hidden">

      <!-- القائمة الجانبية -->
      <Sidebar />

      <!-- الخريطة + نموذج الموقع (متداخلان) -->
      <div class="flex-1 relative overflow-hidden">
        <MapView />
        <LocationForm />
      </div>
    </main>

    <!-- ═══ شاشة التحميل الأولي ═══ -->
    <div
      v-if="store.loading && store.persons.length === 0"
      class="absolute inset-0 bg-slate-900/40 backdrop-blur-sm
             flex items-center justify-center z-50"
    >
      <div class="bg-white rounded-xl shadow-soft-lg px-8 py-6 text-center">
        <div class="text-4xl mb-3 animate-pulse">🗺️</div>
        <div class="text-slate-700 font-bold text-sm">جارٍ تحميل البيانات...</div>
      </div>
    </div>

    <!-- ═══ رسالة خطأ عامة ═══ -->
    <div
      v-if="store.error"
      class="absolute bottom-4 left-4 right-4 md:left-auto md:right-4 md:max-w-md
             bg-red-50 border border-red-300 text-red-800
             rounded-xl shadow-soft-lg px-4 py-3 z-50
             flex items-start gap-3"
    >
      <span class="text-xl">⚠️</span>
      <div class="flex-1 text-sm leading-relaxed">
        <div class="font-bold mb-1">تعذّر تحميل بعض البيانات</div>
        <div class="text-xs">{{ store.error }}</div>
      </div>
      <button
        class="text-red-600 hover:text-red-800 font-bold text-lg leading-none"
        @click="store.clearError()"
        aria-label="إغلاق"
      >×</button>
    </div>

  </div>
</template>