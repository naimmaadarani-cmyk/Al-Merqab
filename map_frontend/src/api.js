// ═══════════════════════════════════════════════════════════
//  api.js  —  عميل HTTP للتواصل مع FastAPI
//  -----------------------------------------------------------
//  الوظائف:
//    ① غلاف بسيط حول fetch() مع معالجة أخطاء موحّدة.
//    ② دوال جاهزة لكل endpoint في الخادم (20 endpoint).
//    ③ لا يعرف عن Vite أو proxy — يستخدم مسارات نسبية /api.
//    ④ يعمل في التطوير (proxy) والإنتاج (نفس الأصل).
//
//  الاستخدام:
//      import { api } from './api'
//      const persons = await api.persons()
//      const locId = await api.createLocation({...})
// ═══════════════════════════════════════════════════════════


// ─── الإعدادات ───
const BASE = '/api'                        // نفس المسار في dev و prod
const DEFAULT_TIMEOUT = 15000              // 15 ثانية كحد أقصى


// ═══════════════════════════════════════════════════════════
//  دالة fetch الأساسية
// ═══════════════════════════════════════════════════════════
async function request(path, options = {}) {
  const url = BASE + path

  // ─── إعداد AbortController للـ timeout ───
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT)

  const config = {
    headers: {
      'Accept': 'application/json',
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(options.headers || {}),
    },
    signal: controller.signal,
    ...options,
  }

  // ─── تحويل body إلى JSON إن كان كائنًا ───
  if (config.body && typeof config.body !== 'string') {
    config.body = JSON.stringify(config.body)
  }

  let response
  try {
    response = await fetch(url, config)
  } catch (err) {
    clearTimeout(timeoutId)

    // ─── تمييز نوع الخطأ ───
    if (err.name === 'AbortError') {
      throw new Error(`⏱️ انتهت مهلة الطلب (${DEFAULT_TIMEOUT / 1000} ثانية)`)
    }
    throw new Error(`🌐 تعذّر الاتصال بالخادم: ${err.message}`)
  } finally {
    clearTimeout(timeoutId)
  }

  // ─── قراءة الحالة ───
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const data = await response.json()
      if (data.detail) {
        detail = typeof data.detail === 'string'
          ? data.detail
          : JSON.stringify(data.detail)
      }
    } catch (_) {
      // تجاهل — الرد ليس JSON
    }
    throw new Error(detail)
  }

  // ─── 204 No Content → لا جسم ───
  if (response.status === 204) return null

  // ─── محاولة قراءة JSON ───
  const text = await response.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch (_) {
    return text
  }
}


// ═══════════════════════════════════════════════════════════
//  واجهة API العامة
// ═══════════════════════════════════════════════════════════
export const api = {

  // ───────────────────────────────────────────────────────
  //  System
  // ───────────────────────────────────────────────────────

  /** فحص سريع لحالة الخادم. */
  health() {
    return request('/health')
  },


  // ───────────────────────────────────────────────────────
  //  Persons (4 endpoints)
  // ───────────────────────────────────────────────────────

  /** قائمة كل الأشخاص مع علامة عضو الفريق. */
  persons() {
    return request('/persons')
  },

  /** الأشخاص الذين لهم موقع واحد على الأقل. */
  personsWithLocations() {
    return request('/persons/with-locations')
  },

  /** الأشخاص الذين لا يوجد لهم أي موقع. */
  personsWithoutLocations() {
    return request('/persons/without-locations')
  },

  /** تفاصيل شخص واحد بالمعرف. */
  person(id) {
    return request(`/persons/${id}`)
  },


  // ───────────────────────────────────────────────────────
  //  Locations (12 endpoints)
  // ───────────────────────────────────────────────────────

  /** كل المواقع على الخريطة. */
  locations() {
    return request('/locations')
  },

  /** قائمة التصنيفات (منزل، عمل، ...). */
  labels() {
    return request('/locations/labels')
  },

  /** قاموس المجموعة لكل شخص (count + groups + colors). */
  locationGroupMap() {
    return request('/locations/group-map')
  },

  /** مواقع شخص معيّن. */
  locationsByPerson(personId) {
    return request(`/locations/by-person/${personId}`)
  },

  /** مواقع مجموعة معيّنة. */
  locationsByGroup(groupId) {
    return request(`/locations/by-group/${groupId}`)
  },

  /** موقع واحد بالمعرف. */
  location(id) {
    return request(`/locations/${id}`)
  },

  /**
   * إنشاء موقع جديد.
   * @param {Object} data - {person_id, address, label, latitude,
   *                          longitude, color, group_id}
   */
  createLocation(data) {
    return request('/locations', {
      method: 'POST',
      body: data,
    })
  },

  /**
   * تعديل موقع — كل الحقول اختيارية.
   * @param {number} id
   * @param {Object} data - أي مجموعة من الحقول القابلة للتعديل
   */
  updateLocation(id, data) {
    return request(`/locations/${id}`, {
      method: 'PATCH',
      body: data,
    })
  },

  /** تعديل لون الدبوس فقط. */
  updateLocationColor(id, color) {
    const params = new URLSearchParams({ color })
    return request(`/locations/${id}/color?${params}`, {
      method: 'PATCH',
    })
  },

  /** تعديل مجموعة الموقع فقط. */
  updateLocationGroup(id, groupId) {
    const params = new URLSearchParams({ group_id: groupId })
    return request(`/locations/${id}/group?${params}`, {
      method: 'PATCH',
    })
  },

  /** حذف موقع. */
  deleteLocation(id) {
    return request(`/locations/${id}`, {
      method: 'DELETE',
    })
  },

  /**
   * تحليل نص/رابط → إحداثيات.
   * @param {string} text - "مثال: العنوان" أو "33.83,35.83" أو رابط GMaps
   * @returns {Promise<{ok, lat, lng, error}>}
   */
  resolveLocation(text) {
    return request('/locations/resolve', {
      method: 'POST',
      body: { text },
    })
  },


  // ───────────────────────────────────────────────────────
  //  Groups (1 endpoint)
  // ───────────────────────────────────────────────────────

  /** قائمة كل المجموعات مع عدّاد الأعضاء. */
  groups() {
    return request('/groups')
  },
}


// ═══════════════════════════════════════════════════════════
//  تصدير افتراضي للاستخدام الأنيق
// ═══════════════════════════════════════════════════════════
export default api