<!-- ═══════════════════════════════════════════════════════════
     Sidebar.vue  —  القائمة الجانبية
     -----------------------------------------------------------
     الوظائف:
       ① فلتر المجموعات (dropdown في الأعلى).
       ② مربع بحث بالاسم/الهاتف/المنطقة.
       ③ قائمة الأشخاص مع:
            - نجمة لعضو الفريق
            - عدّاد المواقع
            - المنطقة
       ④ عند النقر على شخص: يُحدَّد ويظهر في LocationForm.
       ⑤ تمييز بصري للشخص المحدد حاليًا.
     ═══════════════════════════════════════════════════════════ -->

<script setup>
import { ref, computed } from 'vue'
import { useMapStore } from '../stores'

// ─── المخزن ───
const store = useMapStore()

// ─── حالة البحث المحلي ───
const searchQuery = ref('')

// ─── قائمة الأشخاص بعد تطبيق فلتر المجموعة + البحث ───
const filteredPersons = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  let list = store.persons

  // ─── فلتر المجموعة: احتفظ فقط بأعضاء المجموعة ───
  // (نعتمد على locationCountByPerson + مجموعة المواقع)
  if (store.filterGroupId) {
    const personIdsInGroup = new Set(
      store.locations
        .filter(l => l.group_id === store.filterGroupId)
        .map(l => l.person_id)
    )
    list = list.filter(p => personIdsInGroup.has(p.id))
  }

  // ─── فلتر البحث ───
  if (q) {
    list = list.filter(p => {
      const name = (p.full_name || '').toLowerCase()
      const phone = (p.phone || '').toLowerCase()
      const region = (p.region || '').toLowerCase()
      return name.includes(q) || phone.includes(q) || region.includes(q)
    })
  }

  // ─── الترتيب: الفريق أولًا، ثم الأبجدي ───
  return [...list].sort((a, b) => {
    if (a.is_team !== b.is_team) return a.is_team ? -1 : 1
    return (a.full_name || '').localeCompare(b.full_name || '', 'ar')
  })
})

// ─── عدد الأشخاص المعروضين ───
const visibleCount = computed(() => filteredPersons.value.length)

// ─── عند اختيار شخص ───
function handleSelectPerson(id) {
  if (store.selectedPersonId === id) {
    // نقرة ثانية = إلغاء التحديد
    store.clearSelectedPerson()
  } else {
    store.selectPerson(id)
  }
}

// ─── مسح فلتر المجموعة ───
function clearGroupFilter() {
  store.setFilterGroup(null)
}

// ─── مسح البحث ───
function clearSearch() {
  searchQuery.value = ''
}
</script>


<template>
  <aside class="w-72 bg-white border-l border-slate-200 flex flex-col shadow-sm">

    <!-- ═══════════════════════════════════════════════════════ -->
    <!--  رأس القائمة: العنوان + العدّاد                          -->
    <!-- ═══════════════════════════════════════════════════════ -->
    <div class="px-4 py-3 border-b border-slate-200 bg-slate-50">
      <div class="flex items-center justify-between mb-1">
        <h2 class="text-sm font-bold text-slate-700 flex items-center gap-2">
          <span>👥</span>
          <span>الأشخاص</span>
        </h2>
        <span class="text-xs bg-brand-100 text-brand-700 font-bold
                     px-2 py-0.5 rounded-full">
          {{ visibleCount }}
        </span>
      </div>
      <p class="text-[10px] text-slate-400 leading-tight">
        انقر على اسم لتحديده، ثم أضف له موقعًا من النموذج
      </p>
    </div>


    <!-- ═══════════════════════════════════════════════════════ -->
    <!--  الفلاتر: المجموعة + البحث                              -->
    <!-- ═══════════════════════════════════════════════════════ -->
    <div class="px-3 py-3 border-b border-slate-200 space-y-2">

      <!-- ─── فلتر المجموعة ─── -->
      <div>
        <label class="block text-[10px] font-bold text-slate-500 mb-1">
          🎯 المجموعة
        </label>
        <div class="relative">
          <select
            :value="store.filterGroupId"
            @change="store.setFilterGroup($event.target.value ? Number($event.target.value) : null)"
            class="w-full text-xs border border-slate-300 rounded-lg
                   px-3 py-2 bg-white text-slate-700
                   focus:border-brand-500 focus:ring-1 focus:ring-brand-500
                   outline-none transition-smooth appearance-none cursor-pointer"
          >
            <option :value="null">— كل المجموعات —</option>
            <option
              v-for="g in store.groups"
              :key="g.id"
              :value="g.id"
            >
              {{ g.name }} ({{ g.members_count || 0 }})
            </option>
          </select>
          <span class="absolute left-3 top-1/2 -translate-y-1/2
                       pointer-events-none text-slate-400 text-[10px]">
            ▼
          </span>
        </div>

        <!-- زر مسح الفلتر (يظهر عند تفعيله) -->
        <button
          v-if="store.filterGroupId"
          @click="clearGroupFilter"
          class="mt-1 text-[10px] text-brand-600 hover:text-brand-800
                 font-bold flex items-center gap-1"
        >
          <span>×</span>
          <span>إزالة فلتر المجموعة</span>
        </button>
      </div>

      <!-- ─── بحث ─── -->
      <div>
        <label class="block text-[10px] font-bold text-slate-500 mb-1">
          🔍 بحث
        </label>
        <div class="relative">
          <input
            v-model="searchQuery"
            type="text"
            placeholder="اسم / هاتف / منطقة..."
            class="w-full text-xs border border-slate-300 rounded-lg
                   px-3 py-2 bg-white text-slate-700
                   focus:border-brand-500 focus:ring-1 focus:ring-brand-500
                   outline-none transition-smooth pr-8"
          />
          <button
            v-if="searchQuery"
            @click="clearSearch"
            class="absolute left-2 top-1/2 -translate-y-1/2
                   text-slate-400 hover:text-slate-700 text-sm font-bold"
            aria-label="مسح البحث"
          >×</button>
        </div>
      </div>
    </div>


    <!-- ═══════════════════════════════════════════════════════ -->
    <!--  قائمة الأشخاص                                          -->
    <!-- ═══════════════════════════════════════════════════════ -->
    <div class="flex-1 overflow-y-auto">

      <!-- ─── حالة فارغة ─── -->
      <div
        v-if="visibleCount === 0"
        class="text-center text-slate-400 text-xs py-8 px-4"
      >
        <div class="text-2xl mb-2">👤</div>
        <div v-if="searchQuery">لا نتائج لـ «{{ searchQuery }}»</div>
        <div v-else-if="store.filterGroupId">لا أشخاص في هذه المجموعة</div>
        <div v-else>لا يوجد أشخاص</div>
      </div>

      <!-- ─── عناصر الأشخاص ─── -->
      <ul v-else class="divide-y divide-slate-100">
        <li
          v-for="p in filteredPersons"
          :key="p.id"
          @click="handleSelectPerson(p.id)"
          class="px-3 py-2.5 cursor-pointer
                 hover:bg-brand-50 transition-smooth
                 border-r-2 border-transparent"
          :class="{
            'bg-brand-100 border-r-brand-500': store.selectedPersonId === p.id,
          }"
        >
          <div class="flex items-start justify-between gap-2">

            <!-- الاسم + التفاصيل -->
            <div class="flex-1 min-w-0">

              <!-- الاسم مع النجمة -->
              <div class="flex items-center gap-1.5">
                <span
                  v-if="p.is_team"
                  class="text-amber-500 text-xs select-none"
                  title="عضو فريق"
                >⭐</span>
                <span
                  class="text-xs font-bold text-slate-800 truncate"
                  :title="p.full_name"
                >{{ p.full_name || '—' }}</span>
              </div>

              <!-- التفاصيل -->
              <div class="flex items-center gap-2 mt-1 text-[10px] text-slate-500">
                <span v-if="p.phone" class="truncate" :title="p.phone">
                  📞 {{ p.phone }}
                </span>
                <span v-if="p.region" class="truncate" :title="p.region">
                  📍 {{ p.region }}
                </span>
              </div>
            </div>

            <!-- شارة عدد المواقع -->
            <div
              v-if="store.locationCountByPerson[p.id]"
              class="flex-shrink-0 bg-brand-500 text-white
                     text-[10px] font-bold rounded-full
                     px-2 py-0.5 min-w-[24px] text-center"
              :title="`${store.locationCountByPerson[p.id]} موقع`"
            >
              {{ store.locationCountByPerson[p.id] }}
            </div>
          </div>
        </li>
      </ul>
    </div>


    <!-- ═══════════════════════════════════════════════════════ -->
    <!--  تذييل: ملخص الحالة                                     -->
    <!-- ═══════════════════════════════════════════════════════ -->
    <div class="px-3 py-2 border-t border-slate-200 bg-slate-50
                text-[10px] text-slate-500 flex items-center justify-between">
      <span>
        📍 {{ store.locations.length }} موقع
      </span>
      <span v-if="store.filterGroupId" class="text-brand-600 font-bold">
        🎯 مفلتر
      </span>
      <span v-else>
        👥 {{ store.persons.length }} شخص
      </span>
    </div>
  </aside>
</template>