// ═══════════════════════════════════════════════════════════
//  stores.js  —  مخزن Pinia المركزي
//  -----------------------------------------------------------
//  الوظائف:
//    ① تخزين كل بيانات التطبيق في مكان واحد:
//         - persons       (قائمة الأشخاص)
//         - locations     (كل المواقع على الخريطة)
//         - groups        (المجموعات)
//         - labels        (تصنيفات المواقع)
//    ② تخزين حالة الواجهة:
//         - selectedPersonId  (الشخص المختار حاليًا)
//         - filterGroupId     (فلتر المجموعة)
//         - pendingCoords     (إحداثيات من نقرة على الخريطة)
//         - loading, error
//    ③ توفير actions موحّدة تتحدث مع api.js:
//         - loadAll()         (تحميل أولي)
//         - reloadLocations()
//         - createLocation()
//         - deleteLocation()
//         - updateLocationColor()
//         - selectPerson()
//         - clearError()
// ═══════════════════════════════════════════════════════════

import { defineStore } from 'pinia'
import { api } from './api'


export const useMapStore = defineStore('map', {

  // ═══════════════════════════════════════════════════════════
  //  ① الحالة (State)
  // ═══════════════════════════════════════════════════════════
  state: () => ({
    // ─── بيانات الخادم ───
    persons: [],           // [{id, full_name, phone, region, is_team}]
    locations: [],         // [{id, person_id, person_name, latitude, ...}]
    groups: [],            // [{id, name, members_count, ...}]
    labels: [],            // ["منزل", "عمل", ...]

    // ─── حالة الواجهة ───
    selectedPersonId: null,        // الشخص المحدد في القائمة
    filterGroupId: null,           // فلتر المجموعة (null = الكل)
    pendingCoords: null,           // {lat, lng} — من نقرة على الخريطة

    // ─── حالة التحميل والأخطاء ───
    loading: false,
    error: null,
  }),


  // ═══════════════════════════════════════════════════════════
  //  ② الخصائص المُشتقّة (Getters)
  // ═══════════════════════════════════════════════════════════
  getters: {

    /**
     * المواقع المرئية بعد تطبيق فلتر المجموعة.
     * تُستخدم من MapView لرسم الدبابيس.
     */
    visibleLocations(state) {
      if (!state.filterGroupId) return state.locations
      return state.locations.filter(loc => loc.group_id === state.filterGroupId)
    },

    /**
     * الشخص المحدد حاليًا (كائن كامل).
     * تُستخدم من LocationForm لمعرفة من يُضاف له موقع.
     */
    selectedPerson(state) {
      if (!state.selectedPersonId) return null
      return state.persons.find(p => p.id === state.selectedPersonId) || null
    },

    /**
     * المجموعة المحددة حاليًا (كائن كامل) — إن وُجد فلتر.
     */
    selectedGroup(state) {
      if (!state.filterGroupId) return null
      return state.groups.find(g => g.id === state.filterGroupId) || null
    },

    /**
     * عدد المواقع لكل شخص — قاموس {person_id: count}.
     * مفيد لعرض شارة صغيرة بجانب كل اسم.
     */
    locationCountByPerson(state) {
      const map = {}
      for (const loc of state.locations) {
        map[loc.person_id] = (map[loc.person_id] || 0) + 1
      }
      return map
    },

    /**
     * دالة للبحث عن شخص بالمعرف.
     * تُستخدم في LocationForm وفي MapView للـ popups.
     */
    personById: (state) => (id) => {
      return state.persons.find(p => p.id === id) || null
    },

    /**
     * دالة للبحث عن مجموعة بالمعرف.
     */
    groupById: (state) => (id) => {
      if (!id) return null
      return state.groups.find(g => g.id === id) || null
    },

    /**
     * هل التطبيق جاهز للعمل؟
     * نعتبرها جاهزة بعد أول تحميل ناجح.
     */
    isReady(state) {
      return !state.loading
        && state.error === null
        && state.persons.length > 0
    },
  },


  // ═══════════════════════════════════════════════════════════
  //  ③ الإجراءات (Actions)
  // ═══════════════════════════════════════════════════════════
  actions: {

    // ───────────────────────────────────────────────────────
    //  التحميل الكامل (يُستدعى من App.vue عند onMounted)
    // ───────────────────────────────────────────────────────
    async loadAll() {
      this.loading = true
      this.error = null

      try {
        // نجلب كل شيء بالتوازي — أسرع من التسلسل
        const [persons, locations, groups, labelsResp] = await Promise.all([
          api.persons(),
          api.locations(),
          api.groups(),
          api.labels(),
        ])

        this.persons = persons || []
        this.locations = locations || []
        this.groups = groups || []
        this.labels = labelsResp?.labels || []

      } catch (e) {
        this.error = e.message || 'خطأ غير معروف أثناء التحميل.'
        console.error('[store] loadAll:', e)
      } finally {
        this.loading = false
      }
    },


    // ───────────────────────────────────────────────────────
    //  إعادة تحميل المواقع فقط (بعد إضافة/حذف/تعديل)
    // ───────────────────────────────────────────────────────
    async reloadLocations() {
      try {
        const locations = await api.locations()
        this.locations = locations || []
      } catch (e) {
        this.error = `تعذّر تحديث المواقع: ${e.message}`
        console.error('[store] reloadLocations:', e)
      }
    },


    // ───────────────────────────────────────────────────────
    //  إنشاء موقع جديد
    // ───────────────────────────────────────────────────────
    /**
     * @param {Object} payload - {person_id, address, label, latitude,
     *                            longitude, color, group_id}
     * @returns {Promise<Object|null>} - {id, ok} أو null عند الفشل
     */
    async createLocation(payload) {
      try {
        const result = await api.createLocation(payload)
        await this.reloadLocations()
        return result
      } catch (e) {
        this.error = `تعذّر حفظ الموقع: ${e.message}`
        console.error('[store] createLocation:', e)
        return null
      }
    },


    // ───────────────────────────────────────────────────────
    //  حذف موقع
    // ───────────────────────────────────────────────────────
    async deleteLocation(id) {
      try {
        await api.deleteLocation(id)
        await this.reloadLocations()
        return true
      } catch (e) {
        this.error = `تعذّر حذف الموقع: ${e.message}`
        console.error('[store] deleteLocation:', e)
        return false
      }
    },


    // ───────────────────────────────────────────────────────
    //  تعديل لون دبوس موقع
    // ───────────────────────────────────────────────────────
    async updateLocationColor(id, color) {
      try {
        await api.updateLocationColor(id, color)
        // تحديث محلي بدون إعادة تحميل كاملة
        const loc = this.locations.find(l => l.id === id)
        if (loc) loc.color = color
        return true
      } catch (e) {
        this.error = `تعذّر تحديث اللون: ${e.message}`
        return false
      }
    },


    // ───────────────────────────────────────────────────────
    //  تعديل مجموعة موقع
    // ───────────────────────────────────────────────────────
    async updateLocationGroup(id, groupId) {
      try {
        await api.updateLocationGroup(id, groupId)
        await this.reloadLocations()
        return true
      } catch (e) {
        this.error = `تعذّر تحديث المجموعة: ${e.message}`
        return false
      }
    },


    // ───────────────────────────────────────────────────────
    //  تحليل نص/رابط → إحداثيات
    // ───────────────────────────────────────────────────────
    /**
     * @param {string} text
     * @returns {Promise<{ok, lat, lng, error}>}
     */
    async resolveLocation(text) {
      try {
        const result = await api.resolveLocation(text)
        if (result?.ok) {
          this.pendingCoords = { lat: result.lat, lng: result.lng }
        }
        return result
      } catch (e) {
        return { ok: false, lat: null, lng: null, error: e.message }
      }
    },


    // ───────────────────────────────────────────────────────
    //  إدارة التحديد والفلترة
    // ───────────────────────────────────────────────────────
    selectPerson(id) {
      this.selectedPersonId = id
    },

    clearSelectedPerson() {
      this.selectedPersonId = null
    },

    setFilterGroup(id) {
      this.filterGroupId = id
    },


    // ───────────────────────────────────────────────────────
    //  إدارة الإحداثيات المعلّقة (من نقرة على الخريطة)
    // ───────────────────────────────────────────────────────
    setPendingCoords(lat, lng) {
      this.pendingCoords = { lat, lng }
    },

    clearPendingCoords() {
      this.pendingCoords = null
    },


    // ───────────────────────────────────────────────────────
    //  إدارة الخطأ
    // ───────────────────────────────────────────────────────
    clearError() {
      this.error = null
    },
  },
})