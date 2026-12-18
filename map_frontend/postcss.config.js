// ═══════════════════════════════════════════════════════════
//  postcss.config.js  —  إعدادات PostCSS
//  -----------------------------------------------------------
//  الوظائف:
//    ① tailwindcss : يولّد أصناف Tailwind المستخدمة فقط.
//    ② autoprefixer: يضيف بادئات المتصفح (-webkit-, -moz-)
//                    تلقائيًا حسب قائمة browserslist.
// ═══════════════════════════════════════════════════════════

export default {
  plugins: {
    tailwindcss: {},       // يقرأ tailwind.config.js تلقائيًا
    autoprefixer: {},
  },
}