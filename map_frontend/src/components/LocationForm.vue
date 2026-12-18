<!-- ═══════════════════════════════════════════════════════════
     LocationForm.vue  —  نموذج إضافة موقع جديد
     -----------------------------------------------------------
     يظهر في أعلى يسار الخريطة عند تحديد شخص من Sidebar.
     يقرأ pendingCoords من store عند النقر على الخريطة.
     ═══════════════════════════════════════════════════════════ -->

<script setup>
import { ref, computed, watch } from 'vue'
import { useMapStore } from '../stores'

const store = useMapStore()

// ─── حقول النموذج ───
const label = ref('منزل')
const address = ref('')
const color = ref('#2563EB')
const groupId = ref(null)

// ─── حالات داخلية ───
const resolving = ref(false)
const saving = ref(false)
const localMessage = ref('')
const localMessageType = ref('info') // 'info' | 'success' | 'error'


// ─── الشخص المحدد ───
const selectedPerson = computed(() => store.selectedPerson)


// ─── عند تغيير الشخص: أعد تعيين النموذج ───
watch(
  () => store.selectedPersonId,
  () => {
    address.value = ''
    localMessage.value = ''
    // نبقي label/color/groupId لقيمها الافتراضية
  }
)


// ─── عند تغيير pendingCoords: املأ حقل العنوان ───
watch(
  () => store.pendingCoords,
  (coords) => {
    if (!coords) return
    address.value = `${coords.lat.toFixed(5)}, ${coords.lng.toFixed(5)}`
    localMessage.value = '📍 تم تحديد الإحداثيات من الخريطة'
    localMessageType.value = 'info'
  },
  { deep: false }
)


// ─── تحديد الإحداثيات من نص/رابط ───
async function handleResolve() {
  const text = address.value.trim()
  if (!text) {
    setMessage('⚠️ اكتب عنوانًا أو إحداثيات أو رابطًا', 'error')
    return
  }
  resolving.value = true
  setMessage('🌐 جارٍ البحث عن الإحداثيات...', 'info')

  try {
    const result = await store.resolveLocation(text)
    if (result.ok) {
      setMessage(
        `✅ الإحداثيات: ${result.lat.toFixed(5)}, ${result.lng.toFixed(5)}`,
        'success'
      )
    } else {
      setMessage(`⚠️ ${result.error || 'لم يتم العثور على الموقع'}`, 'error')
    }
  } finally {
    resolving.value = false
  }
}


// ─── حفظ الموقع ───
async function handleSave() {
  if (!selectedPerson.value) {
    setMessage('⚠️ اختر شخصًا من القائمة أولًا', 'error')
    return
  }
  if (!address.value.trim()) {
    setMessage('⚠️ اكتب العنوان أو انقر على الخريطة', 'error')
    return
  }

  saving.value = true
  setMessage('💾 جارٍ الحفظ...', 'info')

  try {
    const coords = store.pendingCoords
    const payload = {
      person_id: selectedPerson.value.id,
      label: label.value || 'منزل',
      address: address.value.trim(),
      latitude: coords ? coords.lat : null,
      longitude: coords ? coords.lng : null,
      color: color.value,
      group_id: groupId.value,
    }

    const result = await store.createLocation(payload)
    if (result) {
      setMessage('✅ تم حفظ الموقع بنجاح', 'success')
      // إعادة تعيين
      address.value = ''
      store.clearPendingCoords()
      // اختفِ بعد 1.5 ثانية
      setTimeout(() => {
        if (localMessage.value.startsWith('✅')) {
          localMessage.value = ''
        }
      }, 1500)
    } else {
      setMessage(`❌ ${store.error || 'فشل الحفظ'}`, 'error')
    }
  } finally {
    saving.value = false
  }
}


// ─── إغلاق النموذج ───
function handleClose() {
  store.clearSelectedPerson()
  store.clearPendingCoords()
  address.value = ''
  localMessage.value = ''
}


// ─── مساعد لتعيين الرسائل ───
function setMessage(text, type = 'info') {
  localMessage.value = text
  localMessageType.value = type
}
</script>


<template>
  <!-- ─── يُظهر فقط عند تحديد شخص ─── -->
  <transition
    enter-active-class="transition-all duration-200"
    leave-active-class="transition-all duration-200"
    enter-from-class="opacity-0 -translate-y-2"
    leave-to-class="opacity-0 -translate-y-2"
  >
    <div
      v-if="selectedPerson"
      class="absolute top-4 right-4 z-20
             w-80 bg-white rounded-xl shadow-soft-lg
             border border-slate-200"
    >
      <!-- ═══ رأس النموذج ═══ -->
      <div
        class="bg-gradient-to-l from-brand-800 to-brand-600
               text-white px-4 py-2.5 rounded-t-xl
               flex items-center justify-between"
      >
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-lg flex-shrink-0">📍</span>
          <div class="min-w-0">
            <div class="text-[10px] opacity-80 leading-none">
              إضافة موقع
            </div>
            <div class="text-xs font-bold truncate">
              {{ selectedPerson.full_name }}
            </div>
          </div>
        </div>
        <button
          @click="handleClose"
          class="text-white/70 hover:text-white
                 font-bold text-lg leading-none
                 flex-shrink-0 transition-smooth"
          aria-label="إغلاق"
        >×</button>
      </div>

      <!-- ═══ جسم النموذج ═══ -->
      <div class="p-4 space-y-3">

        <!-- النوع -->
        <div>
          <label class="block text-[10px] font-bold text-slate-500 mb-1">
            🏠 النوع
          </label>
          <select
            v-model="label"
            class="w-full text-xs border border-slate-300 rounded-lg
                   px-3 py-2 bg-white text-slate-700
                   focus:border-brand-500 focus:ring-1 focus:ring-brand-500
                   outline-none transition-smooth"
          >
            <option v-for="lb in store.labels" :key="lb" :value="lb">
              {{ lb }}
            </option>
          </select>
        </div>

        <!-- العنوان -->
        <div>
          <label class="block text-[10px] font-bold text-slate-500 mb-1">
            📝 العنوان / الإحداثيات / رابط Google Maps
          </label>
          <textarea
            v-model="address"
            rows="2"
            placeholder="مثال: المدينة، المنطقة، البلد&#10;أو: 33.8333, 35.8333&#10;أو الصق رابط Google Maps"
            class="w-full text-xs border border-slate-300 rounded-lg
                   px-3 py-2 bg-white text-slate-700 resize-none
                   focus:border-brand-500 focus:ring-1 focus:ring-brand-500
                   outline-none transition-smooth"
          ></textarea>

          <!-- زر تحديد الإحداثيات -->
          <div class="flex gap-2 mt-2">
            <button
              @click="handleResolve"
              :disabled="resolving"
              class="flex-1 text-xs font-bold
                     bg-blue-500 hover:bg-blue-600 text-white
                     disabled:bg-slate-300 disabled:cursor-not-allowed
                     px-3 py-1.5 rounded-lg transition-smooth
                     flex items-center justify-center gap-1"
            >
              <span v-if="resolving">⏳</span>
              <span v-else>🌐</span>
              <span>{{ resolving ? 'جارٍ...' : 'تحديد' }}</span>
            </button>

            <!-- منتقي اللون -->
            <label
              class="w-12 h-8 rounded-lg border-2 border-white shadow-sm
                     cursor-pointer flex-shrink-0 relative overflow-hidden"
              :style="{ backgroundColor: color }"
              title="اختر لون الدبوس"
            >
              <input
                type="color"
                v-model="color"
                class="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
            </label>
          </div>
        </div>

        <!-- المجموعة -->
        <div>
          <label class="block text-[10px] font-bold text-slate-500 mb-1">
            👥 المجموعة
          </label>
          <select
            v-model="groupId"
            class="w-full text-xs border border-slate-300 rounded-lg
                   px-3 py-2 bg-white text-slate-700
                   focus:border-brand-500 focus:ring-1 focus:ring-brand-500
                   outline-none transition-smooth"
          >
            <option :value="null">— بدون مجموعة —</option>
            <option
              v-for="g in store.groups"
              :key="g.id"
              :value="g.id"
            >
              {{ g.name }}
            </option>
          </select>
        </div>

        <!-- رسالة محلية -->
        <div
          v-if="localMessage"
          class="text-[11px] text-center font-bold rounded-lg px-3 py-1.5"
          :class="{
            'bg-brand-50 text-brand-700': localMessageType === 'success',
            'bg-red-50 text-red-700':     localMessageType === 'error',
            'bg-slate-100 text-slate-700': localMessageType === 'info',
          }"
        >
          {{ localMessage }}
        </div>

        <!-- زر الحفظ -->
        <button
          @click="handleSave"
          :disabled="saving"
          class="w-full text-sm font-bold
                 bg-brand-500 hover:bg-brand-600 text-white
                 disabled:bg-slate-300 disabled:cursor-not-allowed
                 px-4 py-2.5 rounded-lg transition-smooth
                 flex items-center justify-center gap-2"
        >
          <span v-if="saving">⏳</span>
          <span v-else>💾</span>
          <span>{{ saving ? 'جارٍ الحفظ...' : 'حفظ الموقع' }}</span>
        </button>

      </div>
    </div>
  </transition>


  <!-- ─── رسالة عند عدم تحديد شخص ─── -->
  <transition
    enter-active-class="transition-all duration-200"
    leave-active-class="transition-all duration-200"
    enter-from-class="opacity-0"
    leave-to-class="opacity-0"
  >
    <div
      v-if="!selectedPerson"
      class="absolute top-4 right-4 z-20
             w-72 bg-white/95 backdrop-blur-sm rounded-xl shadow-soft
             border border-slate-200 p-4
             text-center text-xs text-slate-500
             pointer-events-none select-none"
    >
      <div class="text-2xl mb-1">👈</div>
      اختر شخصًا من القائمة لإضافة موقع
    </div>
  </transition>
</template>