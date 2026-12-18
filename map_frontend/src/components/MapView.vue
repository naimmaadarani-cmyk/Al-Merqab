<!-- ═══════════════════════════════════════════════════════════
     MapView.vue  —  خريطة MapLibre GL التفاعلية
     -----------------------------------------------------------
     الوظائف:
       ① يعرض خريطة MapLibre GL على كامل الشاشة.
       ② يرسم كل المواقع (من store.visibleLocations) كدبابيس.
       ③ كل دبوس له Popup يعرض اسم الشخص + العنوان.
       ④ عند النقر على الخريطة: يحفظ الإحداثيات في pendingCoords.
       ⑤ عند تغيير الفلتر أو إعادة تحميل المواقع: يعيد رسم الدبابيس.
       ⑥ يتعامل مع النقر على دبوس موجود: يمرر الشخص إلى LocationForm.
     ═══════════════════════════════════════════════════════════ -->

<script setup>
import { onMounted, onBeforeUnmount, ref, watch, nextTick } from 'vue'
import maplibregl from 'maplibre-gl'
import { useMapStore } from '../stores'

// ─── المخزن المركزي ───
const store = useMapStore()

// ─── مراجع DOM والخريطة ───
const mapContainer = ref(null)
let map = null
let markers = []           // مصفوفة كائنات Marker الحالية

// ─── الثوابت ───
const MAP_CENTER = [35.8333, 33.8333]    // [lng, lat] — مثال: المدينة، المنطقة
const MAP_ZOOM = 13
const MAP_STYLE = 'https://tiles.openfreemap.org/styles/liberty'


// ═══════════════════════════════════════════════════════════
//  تهيئة الخريطة
// ═══════════════════════════════════════════════════════════
onMounted(() => {
  if (!mapContainer.value) return

  // ✅ تحميل RTL Text Plugin — ضروري لعرض العربية/العبرية بشكل صحيح
  //   بدونه: تظهر الحروف منفصلة ومقلوبة (LTR بدل RTL)
  //   المعامل الثالث (lazy=true) يعني: يُحمَّل فقط عند أول حاجة (لا يبطئ البدء)
  maplibregl.setRTLTextPlugin(
    'https://unpkg.com/@mapbox/mapbox-gl-rtl-text@0.2.3/mapbox-gl-rtl-text.js',
    null,   // callback عند الفشل — null = صامت
    true,   // lazy
  )

  // ─── إنشاء الخريطة ───
  map = new maplibregl.Map({
    container: mapContainer.value,
    style: MAP_STYLE,
    center: MAP_CENTER,
    zoom: MAP_ZOOM,
    attributionControl: true,
  })

  // ─── إضافة أدوات التحكم بالتنقل ───
  map.addControl(
    new maplibregl.NavigationControl({
      showCompass: true,
      showZoom: true,
      visualizePitch: true,
    }),
    'bottom-left',   // في RTL، bottom-left يُقابل bottom-right بصريًا
  )

  // ─── إضافة أداة الموقع الجغرافي (Geolocation) ───
  map.addControl(
    new maplibregl.GeolocateControl({
      positionOptions: { enableHighAccuracy: true },
      trackUserLocation: false,
      showAccuracyCircle: false,
    }),
    'bottom-left',
  )

  // ─── زر ملء الشاشة ───
  map.addControl(new maplibregl.FullscreenControl(), 'bottom-left')

  // ─── عند اكتمال تحميل الخريطة: ارسم الدبابيس ───
  map.on('load', () => {
    drawMarkers()
  })

  // ─── عند نقر المستخدم على الخريطة: حفظ الإحداثيات ───
  map.on('click', (e) => {
    const { lat, lng } = e.lngLat
    store.setPendingCoords(lat, lng)
  })

  // ─── تغيير المؤشر عند المرور على دبوس ───
  map.on('mouseenter', () => {
    map.getCanvas().style.cursor = 'crosshair'
  })
})


// ═══════════════════════════════════════════════════════════
//  تنظيف عند إغلاق المكون
// ═══════════════════════════════════════════════════════════
onBeforeUnmount(() => {
  if (map) {
    map.remove()
    map = null
  }
  markers = []
})


// ═══════════════════════════════════════════════════════════
//  رسم الدبابيس
// ═══════════════════════════════════════════════════════════
function clearMarkers() {
  for (const marker of markers) {
    marker.remove()
  }
  markers = []
}

function drawMarkers() {
  if (!map) return

  clearMarkers()

  const locations = store.visibleLocations
  const newMarkers = []

  for (const loc of locations) {
    // ─── تجاهل المواقع بدون إحداثيات ───
    if (loc.latitude == null || loc.longitude == null) continue

    // ─── HTML للـ Popup ───
    const popupHtml = buildPopupHtml(loc)

    // ─── إنشاء الدبوس ───
    const marker = new maplibregl.Marker({
      color: loc.color || '#2563EB',
      anchor: 'bottom',
    })
      .setLngLat([loc.longitude, loc.latitude])
      .setPopup(
        new maplibregl.Popup({
          offset: 25,
          closeButton: true,
          closeOnClick: true,
          maxWidth: '280px',
        }).setHTML(popupHtml)
      )
      .addTo(map)

    // ─── حفظ البيانات لاستخدامها لاحقًا ───
    marker._locId = loc.id
    marker._personId = loc.person_id

    // ─── عند النقر على الدبوس: مرّر الشخص ───
    marker.getElement().addEventListener('click', (ev) => {
      ev.stopPropagation()      // لا تُمرّر النقرة للخريطة
      store.selectPerson(loc.person_id)
    })

    newMarkers.push(marker)
  }

  markers = newMarkers
}


// ═══════════════════════════════════════════════════════════
//  بناء HTML للـ Popup
// ═══════════════════════════════════════════════════════════
function buildPopupHtml(loc) {
  const name = escapeHtml(loc.person_name || '—')
  const label = escapeHtml(loc.label || 'موقع')
  const address = escapeHtml(loc.address || '')
  const color = loc.color || '#2563EB'
  const groupName = loc.group_name ? escapeHtml(loc.group_name) : null

  return `
    <div dir="rtl" style="font-family:'Segoe UI',Tahoma,Arial; min-width:180px;">
      <div style="font-weight:bold; color:${color}; margin-bottom:6px; font-size:14px;">
        ${name}
      </div>
      <div style="font-size:12px; color:#334155; line-height:1.6;">
        <div><strong>${label}</strong></div>
        ${address ? `<div style="color:#64748B; margin-top:4px;">${address}</div>` : ''}
      </div>
      ${groupName ? `
        <div style="margin-top:8px; padding-top:6px; border-top:1px solid #E2E8F0;
                    font-size:11px; color:#8B5CF6;">
          👥 ${groupName}
        </div>
      ` : ''}
    </div>
  `
}

// ─── حماية بسيطة ضد XSS في النصوص ───
function escapeHtml(text) {
  if (text == null) return ''
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}


// ═══════════════════════════════════════════════════════════
//  مراقبة التغييرات
// ═══════════════════════════════════════════════════════════

// عند تغيير المواقع المرئية (فلتر / إضافة / حذف)
watch(
  () => store.visibleLocations,
  () => {
    if (map && map.loaded()) {
      drawMarkers()
    } else {
      // إن لم تكن الخريطة جاهزة بعد، انتظر قليلًا
      nextTick(() => {
        if (map) map.once('load', drawMarkers)
      })
    }
  },
  { deep: true }
)

// عند تغيير الإحداثيات المعلّقة (نقرة على الخريطة)
watch(
  () => store.pendingCoords,
  (coords) => {
    if (!map || !coords) return
    // حرّك الخريطة لتوسيط الموقع المختار
    // map.flyTo({ center: [coords.lng, coords.lat], zoom: 15 })
  },
  { deep: false }
)
</script>


<template>
  <div ref="mapContainer" class="w-full h-full"></div>

  <!-- ═══ شارة الإحداثيات المعلقة (تظهر عند نقرة) ═══ -->
  <transition
    enter-active-class="transition-opacity duration-200"
    leave-active-class="transition-opacity duration-200"
    enter-from-class="opacity-0"
    leave-to-class="opacity-0"
  >
    <div
      v-if="store.pendingCoords"
      class="absolute top-4 left-1/2 -translate-x-1/2 z-10
             bg-slate-900/90 text-white text-xs font-mono
             px-4 py-2 rounded-lg shadow-soft
             flex items-center gap-3"
    >
      <span>📍</span>
      <span>
        {{ store.pendingCoords.lat.toFixed(5) }},
        {{ store.pendingCoords.lng.toFixed(5) }}
      </span>
      <button
        class="text-slate-400 hover:text-white font-bold text-lg leading-none"
        @click="store.clearPendingCoords()"
        aria-label="إلغاء التحديد"
      >×</button>
    </div>
  </transition>

  <!-- ═══ تعليمات للمستخدم ═══ -->
  <div
    v-if="!store.selectedPersonId"
    class="absolute bottom-4 left-1/2 -translate-x-1/2 z-10
           bg-white/95 backdrop-blur-sm
           border border-slate-200 rounded-xl shadow-soft
           px-5 py-3 text-sm text-slate-700
           pointer-events-none select-none"
  >
    👈 اختر شخصًا من القائمة لإضافة موقع
  </div>
</template>