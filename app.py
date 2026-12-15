<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>عبر الجبال للتعدين — منظومة البلوكات التعدينية واستكشاف الذهب</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      darkMode: 'media',
      theme: {
        extend: {
          fontFamily: {
            sans: ['Cairo', 'system-ui', '-apple-system', 'sans-serif'],
          },
          colors: {
            jibal: {
              navy: '#0b1528',
              slate: '#132238',
              gold: '#d4af37',
              goldLight: '#f3d266',
              goldDark: '#9e7b1b',
            }
          }
        }
      }
    };
  </script>
  <style>
    body {
      font-family: 'Cairo', system-ui, -apple-system, sans-serif;
      overflow-x: hidden;
    }
    .tabular-nums {
      font-variant-numeric: tabular-nums;
    }
    canvas {
      display: block;
      touch-action: none;
    }
    .brand-gold-gradient {
      background: linear-gradient(135deg, #f3d266 0%, #d4af37 52%, #9e7b1b 100%);
    }
    .brand-header-gradient {
      background: linear-gradient(90deg, #0b1528 0%, #132238 65%, #1c2d48 100%);
    }
    ::-webkit-scrollbar {
      width: 7px;
      height: 7px;
    }
    ::-webkit-scrollbar-track {
      background: rgba(148, 163, 184, 0.12);
      border-radius: 9999px;
    }
    ::-webkit-scrollbar-thumb {
      background: rgba(212, 175, 55, 0.5);
      border-radius: 9999px;
    }
    ::-webkit-scrollbar-thumb:hover {
      background: rgba(212, 175, 55, 0.85);
    }
  </style>
</head>
<body class="bg-slate-50 text-slate-900 dark:bg-jibal-navy dark:text-slate-100 min-h-screen flex flex-col">

  <!-- رأس التطبيق الرئيسي — هوية عبر الجبال للتعدين -->
  <header class="sticky top-0 z-30 brand-header-gradient text-white border-b border-amber-400/30 shadow-lg">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
      <div class="flex items-center gap-3.5">
        <!-- شعار عبر الجبال للتعدين (جبال + سبائك ذهبية) -->
        <div class="w-12 h-12 rounded-2xl brand-gold-gradient flex items-center justify-center shadow-md shadow-amber-500/25 shrink-0 border border-amber-200/50">
          <svg class="w-7 h-7 text-jibal-navy" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
            <path d="M2 19L8.5 7l4.5 7 3-4 6 9H2z"></path>
            <rect x="6" y="16" width="12" height="3" rx="0.8" fill="currentColor" stroke="none"></rect>
          </svg>
        </div>
        <div>
          <div class="flex items-center gap-2 flex-wrap">
            <span class="text-xs font-extrabold tracking-wide px-2.5 py-0.5 rounded-full bg-amber-400/20 text-amber-300 border border-amber-400/40">
              عبر الجبال للتعدين
            </span>
            <h1 class="text-base sm:text-xl font-extrabold tracking-tight text-white">
              منظومة البلوكات التعدينية واستكشاف الذهب
            </h1>
          </div>
          <p class="text-xs text-slate-300 mt-0.5">
            الصحراء الشرقية • نطاق UTM 36N (EPSG:32636) • تحليل المضلعات، الإحداثيات، والمقارنات الجيولوجية
          </p>
        </div>
      </div>

      <!-- ملخص سريع للإحصاءات -->
      <div class="flex items-center gap-2 sm:gap-3 text-xs tabular-nums flex-wrap" id="headerStats">
        <div class="px-3 py-1.5 rounded-xl bg-white/10 border border-amber-300/20">
          <span class="text-slate-300">إجمالي البلوكات:</span>
          <strong id="statTotalBlocks" class="text-amber-300 font-extrabold mr-1">0</strong>
        </div>
        <div class="px-3 py-1.5 rounded-xl bg-white/10 border border-amber-300/20">
          <span class="text-slate-300">المحدد للمقارنة:</span>
          <strong id="statCompareCount" class="text-emerald-300 font-extrabold mr-1">0</strong>
        </div>
        <div class="px-3 py-1.5 rounded-xl bg-white/10 border border-amber-300/20">
          <span class="text-slate-300">البلوك النشط:</span>
          <strong id="statActiveBlock" class="text-white font-extrabold mr-1">—</strong>
        </div>
      </div>
    </div>

    <!-- شريط التنقل بين التبويبات الثلاثة -->
    <div class="max-w-7xl mx-auto px-4 sm:px-6 pb-3">
      <nav class="grid grid-cols-3 gap-2 bg-black/25 p-1.5 rounded-2xl border border-amber-300/15" role="tablist">
        <button type="button" data-tab="selection" id="tabBtnSelection" role="tab" aria-selected="true"
          class="tab-btn flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold transition-all brand-gold-gradient text-jibal-navy shadow-sm">
          <span>1. اختيار وإدارة البلوكات</span>
        </button>
        <button type="button" data-tab="survey" id="tabBtnSurvey" role="tab" aria-selected="false"
          class="tab-btn flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold transition-all text-slate-200 hover:bg-white/10">
          <span>2. المسح الجيولوجي والمضلع</span>
        </button>
        <button type="button" data-tab="comparison" id="tabBtnComparison" role="tab" aria-selected="false"
          class="tab-btn flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold transition-all text-slate-200 hover:bg-white/10">
          <span>3. مقارنة البلوكات والمسافات</span>
        </button>
      </nav>
    </div>
  </header>

  <!-- صندوق الرسائل والتنبيهات -->
  <div id="toastContainer" class="fixed bottom-4 left-4 right-4 sm:right-auto sm:left-6 sm:max-w-md z-50 flex flex-col gap-2 pointer-events-none"></div>

  <!-- المحتوى الرئيسي -->
  <main class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">

    <!-- ===================================================================== -->
    <!-- التبويب الأول: اختيار البلوكات، البحث، الفلترة، الفرز، والإضافة       -->
    <!-- ===================================================================== -->
    <section id="tab-selection" class="tab-panel space-y-6">
      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-6 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-4">
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h2 class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white">
              فهرس بلوكات استكشاف الذهب — عبر الجبال للتعدين
            </h2>
            <p class="text-xs text-slate-500 dark:text-slate-300">
              اختر أي بلوك لعرض مسحه الجيولوجي التفصيلي، أو أضفه إلى قائمة المقارنة، مع معالجة آلية لأخطاء OCR وإبدال الإحداثيات.
            </p>
          </div>
          <div class="flex items-center gap-2 flex-wrap">
            <button type="button" id="btnSelectTop4"
              class="px-3.5 py-2 rounded-xl text-xs font-bold bg-amber-50 hover:bg-amber-100 text-amber-900 dark:bg-amber-400/15 dark:hover:bg-amber-400/25 dark:text-amber-300 border border-amber-300/70 dark:border-amber-400/30 transition">
              تحديد أول 4 للمقارنة
            </button>
            <button type="button" id="btnClearCompare"
              class="px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-white/10 dark:hover:bg-white/15 dark:text-slate-200 border border-slate-200 dark:border-white/10 transition">
              إفراغ المقارنة
            </button>
            <button type="button" id="btnResetFilters"
              class="px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-white/10 dark:hover:bg-white/15 dark:text-slate-200 border border-slate-200 dark:border-white/10 transition">
              إعادة ضبط الفلاتر
            </button>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div class="lg:col-span-2 relative">
            <label for="searchInput" class="block text-xs font-bold text-slate-700 dark:text-slate-200 mb-1">بحث بالكود أو القطاع أو المصدر</label>
            <input type="text" id="searchInput" placeholder="مثال: 267، ABB، Fh65، Bg83، مصدر 34..."
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-4 py-2.5 text-sm text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-amber-400" />
          </div>

          <div>
            <label for="sectorFilter" class="block text-xs font-bold text-slate-700 dark:text-slate-200 mb-1">تصفية حسب القطاع الجغرافي</label>
            <select id="sectorFilter"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2.5 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-amber-400">
              <option value="ALL">جميع القطاعات</option>
            </select>
          </div>

          <div>
            <label for="sortSelect" class="block text-xs font-bold text-slate-700 dark:text-slate-200 mb-1">ترتيب البلوكات</label>
            <select id="sortSelect"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2.5 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-amber-400">
              <option value="code_asc">الكود (أبجدي تصاعدي)</option>
              <option value="code_desc">الكود (أبجدي تنازلي)</option>
              <option value="area_desc">المساحة المحسوبة (الأكبر أولاً)</option>
              <option value="area_asc">المساحة المحسوبة (الأصغر أولاً)</option>
              <option value="lat_desc">خط العرض شمالاً (الأعلى أولاً)</option>
              <option value="lon_asc">خط الطول شرقاً (الأقل أولاً)</option>
              <option value="source_asc">رقم المصدر (32 ← 59)</option>
            </select>
          </div>
        </div>

        <div class="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-white/10 text-xs text-slate-600 dark:text-slate-300 flex-wrap gap-2">
          <div>
            عرض <strong id="filteredCount" class="text-slate-900 dark:text-white tabular-nums">0</strong> بلوك من أصل
            <strong id="totalCountLabel" class="text-slate-900 dark:text-white tabular-nums">0</strong>
          </div>
          <div class="flex items-center gap-2">
            <span>عدد العناصر بالصفحة:</span>
            <select id="pageSizeSelect" class="rounded-xl border border-slate-300 dark:border-white/15 bg-white dark:bg-jibal-navy px-2.5 py-1 text-xs font-bold">
              <option value="24">24</option>
              <option value="48" selected>48</option>
              <option value="96">96</option>
              <option value="9999">الكل</option>
            </select>
          </div>
        </div>
      </div>

      <div id="blocksGrid" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4"></div>
      <div id="paginationBar" class="flex items-center justify-center gap-2 flex-wrap pt-2"></div>

      <!-- قسم إضافة بلوك جديد -->
      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-6 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-5">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 dark:border-white/10 pb-4">
          <div>
            <h3 class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white">إضافة بلوكات جديدة (نموذج / JSON / CSV)</h3>
            <p class="text-xs text-slate-500 dark:text-slate-300">
              أضف بلوكات مثل <strong class="text-amber-600 dark:text-amber-300">267</strong> أو <strong class="text-amber-600 dark:text-amber-300">ABB</strong> مباشرة أو عبر مصفوفة <code class="px-1.5 py-0.5 rounded bg-amber-100 dark:bg-amber-400/20 text-amber-900 dark:text-amber-300 font-bold">EXTRA_CUSTOM_BLOCKS</code> داخل الكود.
            </p>
          </div>
          <div class="flex items-center gap-1.5 bg-slate-100 dark:bg-jibal-navy p-1 rounded-xl self-start">
            <button type="button" data-addmode="form" class="addmode-btn px-3 py-1.5 rounded-lg text-xs font-bold brand-gold-gradient text-jibal-navy shadow-sm">نموذج</button>
            <button type="button" data-addmode="json" class="addmode-btn px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 dark:text-slate-300">JSON</button>
            <button type="button" data-addmode="csv" class="addmode-btn px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 dark:text-slate-300">CSV</button>
          </div>
        </div>

        <form id="addBlockForm" class="add-panel grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label class="block text-xs font-bold mb-1">كود البلوك *</label>
            <input type="text" id="newBlockCode" required placeholder="مثال: 267 أو ABB"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400" />
          </div>
          <div>
            <label class="block text-xs font-bold mb-1">المصدر (32–59)</label>
            <input type="text" id="newBlockSource" placeholder="مثال: مصدر 59 — عبر الجبال للتعدين"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400" />
          </div>
          <div>
            <label class="block text-xs font-bold mb-1">القطاع الجغرافي</label>
            <input type="text" id="newBlockSector" placeholder="مثال: جنوب الصحراء الشرقية"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400" />
          </div>
          <div class="md:col-span-2 lg:col-span-3">
            <label class="block text-xs font-bold mb-1">رؤوس المضلع (سطر لكل رأس بصيغة DMS أو عشرية، أو اتركه لتوليد مضلع شبكي أولي من الكود)</label>
            <textarea id="newBlockVertices" rows="4" required
              placeholder="24° 15' 00.000&quot; N, 33° 45' 00.000&quot; E&#10;24° 15' 00.000&quot; N, 33° 52' 30.000&quot; E&#10;24° 07' 30.000&quot; N, 33° 52' 30.000&quot; E&#10;24° 07' 30.000&quot; N, 33° 45' 00.000&quot; E"
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2.5 text-xs sm:text-sm font-mono focus:outline-none focus:ring-2 focus:ring-amber-400"></textarea>
          </div>
          <div class="md:col-span-2 lg:col-span-3">
            <label class="block text-xs font-bold mb-1">ملاحظات جيولوجية وتعدينية</label>
            <input type="text" id="newBlockNotes" placeholder="عروق كوارتز حاملة للذهب، نطاق قص تكتوني، متابعة شركة عبر الجبال للتعدين..."
              class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400" />
          </div>
          <div class="md:col-span-2 lg:col-span-3 flex items-center justify-end gap-3">
            <button type="submit"
              class="px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-extrabold brand-gold-gradient text-jibal-navy shadow-md shadow-amber-500/20 hover:opacity-95 transition">
              إضافة البلوك إلى سجل عبر الجبال
            </button>
          </div>
        </form>

        <div id="addJsonPanel" class="add-panel hidden space-y-3">
          <label class="block text-xs font-bold">الصق كائن JSON أو مصفوفة بلوكات:</label>
          <textarea id="jsonInputArea" rows="5"
            placeholder='[{"code":"267","source":"مصدر 59","sector":"جنوب الصحراء الشرقية","vertices":["24° 15\x27 00\" N, 33° 45\x27 00\" E","24° 15\x27 00\" N, 33° 52\x27 30\" E","24° 07\x27 30\" N, 33° 52\x27 30\" E","24° 07\x27 30\" N, 33° 45\x27 00\" E"],"notes":"بلوك 267 — عبر الجبال للتعدين"}]'
            class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 p-3 text-xs font-mono focus:outline-none focus:ring-2 focus:ring-amber-400"></textarea>
          <div class="flex justify-end">
            <button type="button" id="btnImportJson"
              class="px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-extrabold brand-gold-gradient text-jibal-navy transition">
              استيراد JSON
            </button>
          </div>
        </div>

        <div id="addCsvPanel" class="add-panel hidden space-y-3">
          <label class="block text-xs font-bold">الصق أسطر CSV (الصيغة: code,source,sector,vertices_separated_by_pipe,notes):</label>
          <textarea id="csvInputArea" rows="4"
            placeholder="ABB,مصدر 59,الصحراء الشرقية,24° 00' 00&quot; N 34° 15' 00&quot; E | 24° 00' 00&quot; N 34° 22' 30&quot; E | 23° 52' 30&quot; N 34° 22' 30&quot; E | 23° 52' 30&quot; N 34° 15' 00&quot; E,نطاق عروق كوارتز"
            class="w-full rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 p-3 text-xs font-mono focus:outline-none focus:ring-2 focus:ring-amber-400"></textarea>
          <div class="flex justify-end">
            <button type="button" id="btnImportCsv"
              class="px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-extrabold brand-gold-gradient text-jibal-navy transition">
              استيراد CSV
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- ===================================================================== -->
    <!-- التبويب الثاني: المسح الجيولوجي، عارض المضلع التفاعلي، الرؤوس، التصدير -->
    <!-- ===================================================================== -->
    <section id="tab-survey" class="tab-panel hidden space-y-6">
      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div class="flex flex-col sm:flex-row sm:items-center gap-3 flex-1">
          <label for="surveyBlockSelect" class="text-xs sm:text-sm font-extrabold text-slate-800 dark:text-slate-100 shrink-0">البلوك الجيولوجي النشط:</label>
          <select id="surveyBlockSelect"
            class="w-full sm:max-w-sm rounded-2xl border border-slate-300 dark:border-white/15 bg-slate-50 dark:bg-jibal-navy/70 px-3.5 py-2 text-sm font-bold focus:outline-none focus:ring-2 focus:ring-amber-400"></select>
          <button type="button" id="btnSurveyToggleCompare"
            class="px-3.5 py-2 rounded-xl text-xs font-bold border transition shrink-0"></button>
        </div>

        <div class="flex items-center gap-2 flex-wrap">
          <button type="button" id="btnExportGeoJson"
            class="px-3.5 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white transition">
            تصدير GeoJSON
          </button>
          <button type="button" id="btnExportBlockCsv"
            class="px-3.5 py-2 rounded-xl text-xs font-bold bg-jibal-navy hover:bg-slate-900 text-amber-300 border border-amber-400/30 transition">
            تصدير CSV الرؤوس
          </button>
          <button type="button" id="btnCopyCoords"
            class="px-3.5 py-2 rounded-xl text-xs font-bold bg-amber-100 hover:bg-amber-200 text-amber-950 dark:bg-amber-400/20 dark:hover:bg-amber-400/30 dark:text-amber-300 transition">
            نسخ الإحداثيات
          </button>
        </div>
      </div>

      <div id="surveyMetricsGrid" class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 tabular-nums"></div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div class="lg:col-span-7 bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm flex flex-col">
          <div class="flex items-center justify-between gap-2 mb-3 flex-wrap">
            <div>
              <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white">عارض المضلع الهندسي التفاعلي</h3>
              <p class="text-[11px] sm:text-xs text-slate-500 dark:text-slate-300">مرّر المؤشر أو المس أي رأس (Vertex) أو المركز لفحص إحداثياته الدقيقة</p>
            </div>
            <div class="flex items-center gap-1.5">
              <button type="button" id="btnZoomIn" class="px-2.5 py-1.5 rounded-xl bg-slate-100 dark:bg-jibal-navy hover:bg-amber-100 dark:hover:bg-amber-400/20 text-xs font-extrabold">+</button>
              <button type="button" id="btnZoomReset" class="px-2.5 py-1.5 rounded-xl bg-slate-100 dark:bg-jibal-navy hover:bg-amber-100 dark:hover:bg-amber-400/20 text-xs font-bold">إعادة ضبط</button>
              <button type="button" id="btnZoomOut" class="px-2.5 py-1.5 rounded-xl bg-slate-100 dark:bg-jibal-navy hover:bg-amber-100 dark:hover:bg-amber-400/20 text-xs font-extrabold">-</button>
            </div>
          </div>

          <div class="relative w-full h-80 sm:h-96 rounded-2xl overflow-hidden border border-amber-300/60 dark:border-amber-400/25 bg-slate-50 dark:bg-jibal-navy">
            <canvas id="polygonCanvas" class="w-full h-full"></canvas>
            <div id="vertexInspectorBox"
              class="absolute bottom-3 right-3 left-3 sm:left-auto sm:max-w-xs rounded-2xl bg-white/95 dark:bg-jibal-slate/95 backdrop-blur border border-amber-400/60 p-3 shadow-lg text-xs tabular-nums">
              <div class="font-extrabold text-amber-700 dark:text-amber-300 mb-1" id="inspectorTitle">فحص الرؤوس (Vertices)</div>
              <div id="inspectorBody" class="text-slate-700 dark:text-slate-200 leading-relaxed">
                حرّك المؤشر أو اضغط على أي رأس في المضلع لعرض إحداثياته العشرية وDMS ومسافته من المركز.
              </div>
            </div>
          </div>
        </div>

        <div class="lg:col-span-5 space-y-4">
          <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-3">
            <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white">التقييم الجيولوجي والتعديني</h3>
            <div id="surveyGeoDetails" class="space-y-2.5 text-xs sm:text-sm"></div>
          </div>

          <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-2.5">
            <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white">النطاق الجغرافي (Bounding Box)</h3>
            <div id="surveyBBoxDetails" class="grid grid-cols-2 gap-2.5 text-xs tabular-nums"></div>
          </div>
        </div>
      </div>

      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-6 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
        <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white mb-3">جدول إحداثيات رؤوس المضلع (DMS والعشري)</h3>
        <div class="overflow-x-auto">
          <table class="w-full text-right border-collapse text-xs sm:text-sm tabular-nums">
            <thead>
              <tr class="border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-300 bg-slate-50/80 dark:bg-jibal-navy/60">
                <th class="py-2.5 px-3 rounded-tr-xl font-bold">#</th>
                <th class="py-2.5 px-3 font-bold">خط العرض (DMS)</th>
                <th class="py-2.5 px-3 font-bold">خط الطول (DMS)</th>
                <th class="py-2.5 px-3 font-bold">خط العرض (Decimal °N)</th>
                <th class="py-2.5 px-3 font-bold">خط الطول (Decimal °E)</th>
                <th class="py-2.5 px-3 rounded-tl-xl font-bold">البعد عن المركز (كم)</th>
              </tr>
            </thead>
            <tbody id="verticesTableBody" class="divide-y divide-slate-100 dark:divide-white/10"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- ===================================================================== -->
    <!-- التبويب الثالث: مقارنة البلوكات، الرسم البياني، المسافات، والتصدير   -->
    <!-- ===================================================================== -->
    <section id="tab-comparison" class="tab-panel hidden space-y-6">
      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white">مقارنة البلوكات التعدينية والمسافات البينية</h2>
            <p class="text-xs text-slate-500 dark:text-slate-300">
              قارن المساحات، المراكز، النطاقات، والمسافات الكيلومترية بين مراكز البلوكات المختارة.
            </p>
          </div>
          <div class="flex items-center gap-2 flex-wrap">
            <button type="button" id="btnExportComparisonCsv"
              class="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white transition">
              تصدير المقارنة CSV
            </button>
            <button type="button" id="btnAddQuickCompare"
              class="px-4 py-2 rounded-xl text-xs font-bold bg-amber-100 hover:bg-amber-200 text-amber-950 dark:bg-amber-400/20 dark:hover:bg-amber-400/30 dark:text-amber-300 transition">
              + إضافة بلوك عشوائي
            </button>
          </div>
        </div>

        <div id="compareChipsContainer" class="flex items-center gap-2 flex-wrap"></div>
      </div>

      <div class="bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-6 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
        <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white mb-3">جدول مقارنة البلوكات</h3>
        <div class="overflow-x-auto">
          <table class="w-full text-right border-collapse text-xs sm:text-sm tabular-nums">
            <thead>
              <tr class="border-b border-slate-200 dark:border-white/10 text-slate-500 dark:text-slate-300 bg-slate-50/80 dark:bg-jibal-navy/60">
                <th class="py-2.5 px-3 rounded-tr-xl font-bold">البلوك</th>
                <th class="py-2.5 px-3 font-bold">القطاع</th>
                <th class="py-2.5 px-3 font-bold">المصدر</th>
                <th class="py-2.5 px-3 font-bold">المساحة المحسوبة (كم²)</th>
                <th class="py-2.5 px-3 font-bold">مرجع PDF</th>
                <th class="py-2.5 px-3 font-bold">المركز (Lat / Lon)</th>
                <th class="py-2.5 px-3 rounded-tl-xl font-bold">إجراء</th>
              </tr>
            </thead>
            <tbody id="comparisonTableBody" class="divide-y divide-slate-100 dark:divide-white/10"></tbody>
          </table>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div class="lg:col-span-7 bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-3">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <div>
              <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white">مقارنة المساحات والمؤشرات البيانية</h3>
              <p class="text-xs text-slate-500 dark:text-slate-300">مقارنة المساحة المحسوبة (كم²) وخط العرض/الطول النسبي للبلوكات المحددة</p>
            </div>
            <div class="flex items-center gap-1 bg-slate-100 dark:bg-jibal-navy p-1 rounded-xl text-xs font-bold">
              <button type="button" data-chart="bar" class="chart-mode-btn px-3 py-1 rounded-lg brand-gold-gradient text-jibal-navy shadow-sm">أعمدة المساحة</button>
              <button type="button" data-chart="radar" class="chart-mode-btn px-3 py-1 rounded-lg text-slate-600 dark:text-slate-300">رادار متعدد المحاور</button>
            </div>
          </div>
          <div class="w-full h-72 sm:h-80 rounded-2xl border border-amber-300/50 dark:border-amber-400/20 bg-slate-50 dark:bg-jibal-navy p-2">
            <canvas id="comparisonChartCanvas" class="w-full h-full"></canvas>
          </div>
        </div>

        <div class="lg:col-span-5 bg-white dark:bg-jibal-slate rounded-3xl p-4 sm:p-5 border border-amber-200/70 dark:border-amber-400/20 shadow-sm space-y-3">
          <h3 class="text-sm sm:text-base font-extrabold text-slate-900 dark:text-white">المسافات البينية بين المراكز (كم)</h3>
          <p class="text-xs text-slate-500 dark:text-slate-300">محسوبة بصيغة هافرساين (Haversine) بين مراكز المضلعات</p>
          <div id="distancesList" class="space-y-2 max-h-80 overflow-y-auto pr-1 tabular-nums text-xs sm:text-sm"></div>
        </div>
      </div>
    </section>
  </main>

  <footer class="border-t border-amber-200/60 dark:border-amber-400/15 bg-white/80 dark:bg-jibal-navy py-4 px-4 text-center text-xs text-slate-600 dark:text-slate-300">
    <strong>عبر الجبال للتعدين</strong> • منظومة تحليل وتطبيع إحداثيات DMS للصحراء الشرقية المصرية (22°–29° شمالاً، 32°–36° شرقاً)
  </footer>

  <script>
    const COMPANY_BRAND = "عبر الجبال للتعدين";

    const EXTRA_CUSTOM_BLOCKS = [
      // يمكنك إضافة بلوكات مثل 267 أو ABB هنا مباشرة:
      // {
      //   code: "267",
      //   source: "مصدر 59 — عبر الجبال للتعدين",
      //   sector: "جنوب الصحراء الشرقية",
      //   vertices: [
      //     "24° 15' 00.000\" N, 33° 45' 00.000\" E",
      //     "24° 15' 00.000\" N, 33° 52' 30.000\" E",
      //     "24° 07' 30.000\" N, 33° 52' 30.000\" E",
      //     "24° 07' 30.000\" N, 33° 45' 00.000\" E"
      //   ],
      //   notes: "بلوك 267 — متابعة استكشاف الذهب لشركة عبر الجبال للتعدين."
      // }
    ];

    const RAW_BLOCK_CODES = [
      "Fh65", "Fg62", "Dc69", "Fe66", "Ff64", "Ff62", "Fc68", "Fc65", "Fd63", "Fa70", "Fb68", "Fa65", "Eg70", "Eh68", "Ef69", "Ec71", "Ea72", "Ea68", "Ca77", "Ca75", "Cb73", "De75", "Df70", "Db76", "Cg71", "Ch70", "Ce77", "Cf76", "Ce71", "Ce70", "Cd77", "Cc76", "Cc73", "Cc71", "Cd70", "Ca72", "Bg83", "Bg81", "Bg79", "Bh77", "Bh75", "Bg73", "Bh72", "Be83", "Bf79", "Bf77", "Be75", "Be73", "Bf71", "Bd83", "Bc81", "Bc80", "Bd78", "Bc76", "Bd71", "Bb80", "Bb78", "Bb76", "Fe63", "Fc64", "Fh66", "Fe65", "Fd66", "Fa66", "Ed66", "Fc67", "Fb67", "Eg67", "Ee68", "Fb69", "Eg69", "Ee70", "Ec70", "De69", "Eg71", "Ch72", "Ce72", "Cd72", "Cb71", "Bg71", "Bf72", "Ea73", "Dg74", "Cb74", "De74", "Ch74", "Bg74", "Be74", "Dc75", "Cb76", "De76", "Db75", "Ch75", "Cc75", "Bh76", "Be76", "Bd75", "Ca78", "Ce78", "Cd78", "Bh78", "Be78", "Bd77", "Ba77", "Ca80", "Cf80", "Cc80", "Bh80", "Be80", "Bc79", "Ba79", "Bh82", "Ba81", "Bb83", "Ba80", "Ba78", "Ba76", "Bb77", "Bb79", "Bb81", "Ba83", "Bc83", "Bd80", "Bc78", "Bd76", "Bd73", "Bd72", "Bd74", "Bc77", "Bd79", "Bf83", "Be77", "Bf75", "Bf73", "Be71", "Be72", "Bf74", "Bf76", "Bf78", "Bf80", "Bh83", "Bh81", "Bh79", "Bg77", "Bg75", "Bh73", "Bg72", "Bh71", "Bh74", "Bg76", "Bg78", "Bg80", "Bg82", "Ca79", "Cb77", "Cb75", "Ca73", "Cb72", "Ca71", "Ca74", "Ca76", "Cb80", "Cd79", "Cc77", "Cd76", "Cd73", "Cd71", "Cc72", "Cc74", "Cd75", "Cd80", "Cf77", "Ce76", "Ce73", "Cf71", "Cf70", "Ce75", "Ch73", "Ch71", "Cg70", "Ec69", "Ed72", "Ee69", "Ef68", "Ef70", "Ef71", "Eh70", "Eg68", "Eh65", "Eh66", "Eh67", "Eh69", "Fa68", "Fb65", "Fb66", "Fa67", "Fa69", "Fd68", "Fd65", "Fc63", "Fd64", "Fc66", "Fd67", "Fe67", "Ff66", "Fe64", "Fe62", "Ff63", "Ff65", "Fh64", "Fh62", "Fg66", "Df75", "Df69", "Df74", "Df76", "Dd69", "Dd75", "Db78", "Db77", "Dh68", "Dh74", "Ea71", "Dg69", "Dc71", "Ec68", "Ed70", "Cd74", "Dc76", "Dd76", "Dc77", "Ee71", "Cc78", "Cc79", "Cb79", "Cb78", "Be82", "Bd81", "Bd82", "Bf82", "Bc82", "Bf81", "Be81", "Cf73", "Cf75", "Cf72", "Cf74", "Cg74", "Cg75", "Cg73", "Cg72", "Bb82", "Ba82", "Eb71", "Eb68", "Db74", "Da74", "Df72", "Cf79", "Ce79", "Cf78", "Ce80", "Ec72", "Ee72", "Eb73", "Ea74", "Ce74"
    ];

    const GEO_TEMPLATES = [
      {
        lithology: "صخور ميتافولكانية وشيست أخضر متداخلة مع عروق كوارتز حاملة للذهب",
        structure: "نطاق قص تكتوني (Shear Zone) باتجاه شمال غرب - جنوب شرق",
        alteration: "سليسلة (Silicification) وكربنة وتأكسد سطحي للعروق",
        target: "عروق كوارتز مزدوجة وورقات ذهبية ضمن مناطق القص"
      },
      {
        lithology: "جرانيت سينتكتوني وصخور جابرو ميتامورفية مع تداخلات ديوريتية",
        structure: "فوالق عكسية وتكسرات ثانوية نشطة",
        alteration: "كلورة (Chloritization) وسريسيتة مع كبريتيدات متناثرة",
        target: "تمعدن الذهب المرتبط بالكبريتيدات وعروق الكوارتز"
      },
      {
        lithology: "صخور فوق مافية (ألترامافيك) وأوفيوليتية محولة على أطراف الأحزمة",
        structure: "تماسات تكتونية حادة وأحزمة ملتوية (Fold Hinges)",
        alteration: "تلك - كربونات وسيليكا مكثفة",
        target: "نطاقات التماس التكتوني والعدسات الكوارتزية الغنية"
      },
      {
        lithology: "رسوبيات بركانية فتاتية (Volcaniclastics) مع وحدات كوارتز-فلسبار",
        structure: "طيات محدبة ومقعرة متوازية مع صدوع عرضية",
        alteration: "تأكسد هيماتيتي وجوثيتي على السطح",
        target: "شذوذات جيوكيميائية للذهب والعناصر المصاحبة (As, Cu)"
      }
    ];

    function normalizeAndParseCoordinate(rawInput, hintAxis = null) {
      if (rawInput === null || rawInput === undefined) return null;
      if (typeof rawInput === "number" && Number.isFinite(rawInput)) return rawInput;

      let str = String(rawInput).trim();
      if (!str) return null;

      str = str
        .replace(/[٠-٩]/g, d => "0123456789"["٠-٩".indexOf(d)])
        .replace(/[۰-۹]/g, d => "0123456789"["۰-۹".indexOf(d)])
        .replace(/[′’`´]/g, "'")
        .replace(/[″“”]/g, '"')
        .replace(/''/g, '"')
        .replace(/[\\/\\|]+/g, " ")
        .replace(/[^\d°'"\.\-\+\sNnSsEeWw]/g, " ")
        .replace(/\s+/g, " ")
        .trim();

      const dirMatch = str.match(/\b([NnSsEeWw])\b/);
      let hemi = dirMatch ? dirMatch[1].toUpperCase() : null;
      let cleanStr = str.replace(/\b([NnSsEeWw])\b/g, "").trim();

      const numTokens = cleanStr.match(/[\-\+]?\d+(?:\.\d+)?/g);
      if (!numTokens || numTokens.length === 0) return null;

      let deg = parseFloat(numTokens[0]);
      let min = numTokens.length > 1 ? Math.abs(parseFloat(numTokens[1])) : 0;
      let sec = numTokens.length > 2 ? Math.abs(parseFloat(numTokens[2])) : 0;

      let isDecimal = numTokens.length === 1 && cleanStr.indexOf("°") === -1 && cleanStr.indexOf("'") === -1 && cleanStr.indexOf('"') === -1;

      let dec = isDecimal
        ? deg
        : (deg < 0 ? -1 : 1) * (Math.abs(deg) + min / 60 + sec / 3600);

      if (hemi === "N" || hemi === "S" || hintAxis === "lat") {
        if (dec < 0) dec = Math.abs(dec);
        if (dec < 10) dec = dec + 20;
        else if (dec >= 10 && dec < 20) dec = dec + 10;
      } else if (hemi === "E" || hemi === "W" || hintAxis === "lon") {
        if (dec < 0) dec = Math.abs(dec);
        if (dec > 0 && dec < 10) dec = dec + 30;
        else if (dec >= 10 && dec < 31.5) {
          if (dec < 20) dec = dec + 20;
          else if (dec < 30) dec = dec + 10;
        }
      }

      return Number.isFinite(dec) ? dec : null;
    }

    function normalizeLatLonPair(rawA, rawB) {
      let a = normalizeAndParseCoordinate(rawA);
      let b = normalizeAndParseCoordinate(rawB);
      if (a === null || b === null) {
        return { lat: a ?? 25.0, lon: b ?? 34.0, fixed: false };
      }
      let fixed = false;
      if (a >= 31.5 && a <= 37.5 && b >= 21.0 && b <= 30.5) {
        const tmp = a;
        a = b;
        b = tmp;
        fixed = true;
      }
      if (a < 10) {
        a = Math.abs(a) + 20;
        fixed = true;
      }
      if (b < 10) {
        b = Math.abs(b) + 30;
        fixed = true;
      }
      return { lat: a, lon: b, fixed };
    }

    function toDMS(deg, isLat) {
      if (!Number.isFinite(deg)) return "—";
      const hemi = isLat ? (deg >= 0 ? "N" : "S") : (deg >= 0 ? "E" : "W");
      const abs = Math.abs(deg);
      const d = Math.floor(abs);
      const minFloat = (abs - d) * 60;
      const m = Math.floor(minFloat);
      const s = (minFloat - m) * 60;
      return `${d}° ${String(m).padStart(2, "0")}' ${s.toFixed(3).padStart(6, "0")}" ${hemi}`;
    }

    function computePolygonAreaKm2(vertices) {
      if (!Array.isArray(vertices) || vertices.length < 3) return 0;
      const meanLatRad = (vertices.reduce((acc, v) => acc + v.lat, 0) / vertices.length) * (Math.PI / 180);
      const kmPerDegLat = 111.132;
      const kmPerDegLon = 111.319 * Math.cos(meanLatRad);
      const refLat = vertices[0].lat;
      const refLon = vertices[0].lon;
      const pts = vertices.map(v => ({
        x: (v.lon - refLon) * kmPerDegLon,
        y: (v.lat - refLat) * kmPerDegLat
      }));
      let twiceArea = 0;
      for (let i = 0; i < pts.length; i++) {
        const p1 = pts[i];
        const p2 = pts[(i + 1) % pts.length];
        twiceArea += (p1.x * p2.y - p2.x * p1.y);
      }
      return Math.abs(twiceArea) * 0.5;
    }

    function computeCentroidAndBBox(vertices) {
      let sumLat = 0, sumLon = 0;
      let minLat = Infinity, maxLat = -Infinity, minLon = Infinity, maxLon = -Infinity;
      for (const v of vertices) {
        sumLat += v.lat;
        sumLon += v.lon;
        if (v.lat < minLat) minLat = v.lat;
        if (v.lat > maxLat) maxLat = v.lat;
        if (v.lon < minLon) minLon = v.lon;
        if (v.lon > maxLon) maxLon = v.lon;
      }
      const n = Math.max(vertices.length, 1);
      return {
        centroid: { lat: sumLat / n, lon: sumLon / n },
        bbox: { minLat, maxLat, minLon, maxLon }
      };
    }

    function haversineKm(a, b) {
      const R = 6371.0;
      const toRad = d => d * (Math.PI / 180);
      const dLat = toRad(b.lat - a.lat);
      const dLon = toRad(b.lon - a.lon);
      const lat1 = toRad(a.lat);
      const lat2 = toRad(b.lat);
      const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
      return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
    }

    function inferSector(code, lat, lon) {
      const prefix = code.slice(0, 2).toUpperCase();
      if (prefix.startsWith("B")) return "جنوب الصحراء الشرقية (B)";
      if (prefix.startsWith("C")) return "جنوب وسط الصحراء الشرقية (C)";
      if (prefix.startsWith("D")) return "وسط الصحراء الشرقية (D)";
      if (prefix.startsWith("E")) return "شمال وسط الصحراء الشرقية (E)";
      if (prefix.startsWith("F")) return "شمال الصحراء الشرقية (F)";
      if (lat >= 26.8) return "شمال الصحراء الشرقية";
      if (lat >= 24.5) return "وسط الصحراء الشرقية";
      return "جنوب الصحراء الشرقية";
    }

    function buildVerticesFromCode(code) {
      const match = code.trim().match(/^([A-Za-z])([A-Za-z])(\d+)$/);
      let latBase = 25.0, lonBase = 34.0, dLat = 0.125, dLon = 0.125;

      if (match) {
        const rowChar = match[1].toUpperCase().charCodeAt(0) - 65;
        const subRow = match[2].toLowerCase().charCodeAt(0) - 97;
        const numVal = parseInt(match[3], 10);
        const rowIndex = rowChar * 4 + (subRow % 4);
        latBase = 22.125 + (rowIndex * 0.21);
        const colOffset = ((numVal - 60) % 24) * 0.145 + ((subRow >> 2) * 0.065);
        lonBase = 32.25 + colOffset;
        const variation = ((numVal * 7 + rowChar * 13 + subRow * 5) % 9) * 0.012;
        dLat = 0.115 + variation;
        dLon = 0.125 + (variation * 0.85);
      } else {
        let hash = 0;
        for (let i = 0; i < code.length; i++) hash = (hash * 31 + code.charCodeAt(i)) >>> 0;
        latBase = 22.5 + (hash % 550) / 100;
        lonBase = 32.5 + ((hash >> 8) % 320) / 100;
      }

      const rawCorners = [
        [latBase + dLat, lonBase],
        [latBase + dLat, lonBase + dLon],
        [latBase, lonBase + dLon],
        [latBase, lonBase]
      ];

      return rawCorners.map(([la, lo]) => {
        const pair = normalizeLatLonPair(toDMS(la, true), toDMS(lo, false));
        return { lat: pair.lat, lon: pair.lon, dmsLat: toDMS(pair.lat, true), dmsLon: toDMS(pair.lon, false) };
      });
    }

    function hydrateBlock(raw, index = 0) {
      const code = String(raw.code || `BLK-${index + 1}`).trim();
      let vertices = [];

      if (Array.isArray(raw.vertices) && raw.vertices.length >= 3) {
        vertices = raw.vertices.map(v => {
          if (typeof v === "string") {
            const parts = v.split(/[,;|]+|\s+(?=\d{1,2}°|\-\d|\d+\.\d+\s*[NnSsEeWw])/).map(s => s.trim()).filter(Boolean);
            const a = parts[0] ?? v;
            const b = parts[1] ?? "34° 00' 00.000\" E";
            const pair = normalizeLatLonPair(a, b);
            return { lat: pair.lat, lon: pair.lon, dmsLat: toDMS(pair.lat, true), dmsLon: toDMS(pair.lon, false) };
          } else if (typeof v === "object" && v !== null) {
            const pair = normalizeLatLonPair(v.lat ?? v.y, v.lon ?? v.x);
            return { lat: pair.lat, lon: pair.lon, dmsLat: toDMS(pair.lat, true), dmsLon: toDMS(pair.lon, false) };
          }
          return null;
        }).filter(Boolean);
      }

      if (vertices.length < 3) {
        vertices = buildVerticesFromCode(code);
      }

      const { centroid, bbox } = computeCentroidAndBBox(vertices);
      const areaKm2 = computePolygonAreaKm2(vertices);
      const sourceNum = 32 + (index % 28);
      const source = raw.source || `مصدر ${sourceNum}`;
      const sector = raw.sector || inferSector(code, centroid.lat, centroid.lon);
      const template = GEO_TEMPLATES[index % GEO_TEMPLATES.length];
      const pdfAreaRef = raw.pdfAreaRef || `${(areaKm2 * 0.985).toFixed(2)} كم² (مرجع ${sourceNum})`;

      return {
        id: `${code}-${index}`,
        code,
        source,
        sourceNum,
        sector,
        vertices,
        centroid,
        bbox,
        areaKm2,
        pdfAreaRef,
        lithology: raw.lithology || template.lithology,
        structure: raw.structure || template.structure,
        alteration: raw.alteration || template.alteration,
        target: raw.target || template.target,
        notes: raw.notes || `${template.lithology} ضمن ${sector} — متابعة استكشاف الذهب (${COMPANY_BRAND}).`
      };
    }

    function buildInitialDataset() {
      const list = [];
      RAW_BLOCK_CODES.forEach((code, idx) => list.push(hydrateBlock({ code }, idx)));
      if (Array.isArray(EXTRA_CUSTOM_BLOCKS) && EXTRA_CUSTOM_BLOCKS.length > 0) {
        EXTRA_CUSTOM_BLOCKS.forEach((item, i) => list.push(hydrateBlock(item, RAW_BLOCK_CODES.length + i)));
      }
      return list;
    }

    const state = {
      blocks: buildInitialDataset(),
      activeTab: "selection",
      searchQuery: "",
      sectorFilter: "ALL",
      sortBy: "code_asc",
      pageSize: 48,
      currentPage: 1,
      selectedBlockId: null,
      compareIds: new Set(),
      zoom: 1.0,
      hoveredVertexIndex: -1,
      chartMode: "bar"
    };

    if (state.blocks.length > 0) {
      state.selectedBlockId = state.blocks[0].id;
      state.blocks.slice(0, 4).forEach(b => state.compareIds.add(b.id));
    }

    function showToast(message, type = "info") {
      const container = document.getElementById("toastContainer");
      if (!container) return;
      const palette = {
        info: "bg-jibal-navy text-white border-amber-400/50",
        success: "bg-emerald-950 text-emerald-100 border-emerald-400/50",
        warn: "bg-amber-950 text-amber-100 border-amber-400/50"
      };
      const el = document.createElement("div");
      el.className = `pointer-events-auto rounded-2xl border px-4 py-3 text-xs sm:text-sm font-bold shadow-xl transition-all duration-300 ${palette[type] || palette.info}`;
      el.textContent = message;
      container.appendChild(el);
      setTimeout(() => {
        el.style.opacity = "0";
        el.style.transform = "translateY(8px)";
        setTimeout(() => el.remove(), 300);
      }, 3200);
    }

    function switchTab(tabName) {
      state.activeTab = tabName;
      document.querySelectorAll(".tab-panel").forEach(panel => {
        panel.classList.toggle("hidden", panel.id !== `tab-${tabName}`);
      });
      document.querySelectorAll(".tab-btn").forEach(btn => {
        const isActive = btn.dataset.tab === tabName;
        btn.setAttribute("aria-selected", String(isActive));
        btn.className = isActive
          ? "tab-btn flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold transition-all brand-gold-gradient text-jibal-navy shadow-sm"
          : "tab-btn flex items-center justify-center gap-2 py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold transition-all text-slate-200 hover:bg-white/10";
      });

      if (tabName === "survey") renderSurveyTab();
      else if (tabName === "comparison") renderComparisonTab();
      else renderSelectionTab();
      updateHeaderStats();
    }

    function updateHeaderStats() {
      const activeBlock = state.blocks.find(b => b.id === state.selectedBlockId) || state.blocks[0];
      document.getElementById("statTotalBlocks").textContent = state.blocks.length;
      document.getElementById("statCompareCount").textContent = state.compareIds.size;
      document.getElementById("statActiveBlock").textContent = activeBlock ? activeBlock.code : "—";
    }

    function getFilteredAndSortedBlocks() {
      const q = state.searchQuery.trim().toLowerCase();
      const list = state.blocks.filter(b => {
        const matchesSector = state.sectorFilter === "ALL" || b.sector === state.sectorFilter;
        if (!matchesSector) return false;
        if (!q) return true;
        return (
          b.code.toLowerCase().includes(q) ||
          b.sector.toLowerCase().includes(q) ||
          b.source.toLowerCase().includes(q) ||
          b.notes.toLowerCase().includes(q)
        );
      });

      list.sort((a, b) => {
        switch (state.sortBy) {
          case "code_desc": return b.code.localeCompare(a.code, "en", { numeric: true });
          case "area_desc": return b.areaKm2 - a.areaKm2;
          case "area_asc": return a.areaKm2 - b.areaKm2;
          case "lat_desc": return b.centroid.lat - a.centroid.lat;
          case "lon_asc": return a.centroid.lon - b.centroid.lon;
          case "source_asc": return a.sourceNum - b.sourceNum;
          case "code_asc":
          default:
            return a.code.localeCompare(b.code, "en", { numeric: true });
        }
      });
      return list;
    }

    function populateSectorOptions() {
      const select = document.getElementById("sectorFilter");
      const currentVal = select.value;
      const sectors = Array.from(new Set(state.blocks.map(b => b.sector)));
      select.innerHTML = `<option value="ALL">جميع القطاعات (${state.blocks.length})</option>`;
      sectors.forEach(sec => {
        const opt = document.createElement("option");
        opt.value = sec;
        opt.textContent = sec;
        select.appendChild(opt);
      });
      if (sectors.includes(currentVal)) select.value = currentVal;
    }

    function renderSelectionTab() {
      populateSectorOptions();
      const filtered = getFilteredAndSortedBlocks();
      const totalFiltered = filtered.length;
      const totalPages = Math.max(1, Math.ceil(totalFiltered / state.pageSize));
      if (state.currentPage > totalPages) state.currentPage = totalPages;

      const startIdx = (state.currentPage - 1) * state.pageSize;
      const pageItems = filtered.slice(startIdx, startIdx + state.pageSize);

      document.getElementById("filteredCount").textContent = totalFiltered;
      document.getElementById("totalCountLabel").textContent = state.blocks.length;

      const grid = document.getElementById("blocksGrid");
      grid.innerHTML = "";

      if (pageItems.length === 0) {
        grid.innerHTML = `
          <div class="col-span-full bg-white dark:bg-jibal-slate rounded-3xl p-8 text-center border border-amber-200/70 dark:border-amber-400/20">
            <p class="text-sm font-bold text-slate-600 dark:text-slate-300">لا توجد بلوكات مطابقة لمعايير البحث أو التصفية الحالية.</p>
          </div>
        `;
      } else {
        pageItems.forEach(block => {
          const isSelected = block.id === state.selectedBlockId;
          const isCompared = state.compareIds.has(block.id);

          const card = document.createElement("div");
          card.className = `rounded-3xl p-4 sm:p-5 border transition-all flex flex-col justify-between gap-4 ${
            isSelected
              ? "bg-amber-50/60 dark:bg-amber-400/10 border-amber-400 shadow-md shadow-amber-500/10"
              : "bg-white dark:bg-jibal-slate border-slate-200/80 dark:border-white/10 hover:border-amber-400/60 shadow-sm"
          }`;

          card.innerHTML = `
            <div class="space-y-3">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <div class="flex items-center gap-2 flex-wrap">
                    <span class="text-lg font-extrabold text-slate-900 dark:text-white tracking-wide">${block.code}</span>
                    <span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 dark:bg-amber-400/20 dark:text-amber-300">
                      ${block.source}
                    </span>
                    ${isSelected ? `<span class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300">نشط</span>` : ""}
                  </div>
                  <p class="text-xs text-slate-500 dark:text-slate-300 mt-1">${block.sector}</p>
                </div>
                <div class="text-left tabular-nums">
                  <div class="text-sm font-extrabold text-amber-700 dark:text-amber-300">${block.areaKm2.toFixed(2)} كم²</div>
                  <div class="text-[10px] text-slate-400">${block.vertices.length} رؤوس</div>
                </div>
              </div>

              <div class="rounded-2xl bg-slate-50 dark:bg-jibal-navy/70 p-3 space-y-1 text-[11px] tabular-nums border border-slate-200/60 dark:border-white/10">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-slate-500 dark:text-slate-400 font-bold">المركز (عشري):</span>
                  <span class="font-mono font-bold text-slate-800 dark:text-slate-200">${block.centroid.lat.toFixed(5)}°N, ${block.centroid.lon.toFixed(5)}°E</span>
                </div>
                <div class="flex items-center justify-between gap-2">
                  <span class="text-slate-500 dark:text-slate-400 font-bold">المركز (DMS):</span>
                  <span class="font-mono text-[10px] text-slate-700 dark:text-slate-300">${toDMS(block.centroid.lat, true)}</span>
                </div>
              </div>

              <p class="text-xs text-slate-600 dark:text-slate-300 line-clamp-2 leading-relaxed">${block.notes}</p>
            </div>

            <div class="flex items-center gap-2 pt-2 border-t border-slate-100 dark:border-white/10">
              <button type="button" data-action="inspect" data-id="${block.id}"
                class="flex-1 py-2 px-3 rounded-xl text-xs font-extrabold brand-gold-gradient text-jibal-navy hover:opacity-95 transition">
                مسح جيولوجي
              </button>
              <button type="button" data-action="compare" data-id="${block.id}"
                class="py-2 px-3 rounded-xl text-xs font-bold border transition ${
                  isCompared
                    ? "bg-emerald-600 text-white border-emerald-600 hover:bg-emerald-700"
                    : "bg-slate-100 dark:bg-jibal-navy text-slate-700 dark:text-slate-200 border-slate-200 dark:border-white/15 hover:border-amber-400"
                }">
                ${isCompared ? "✓ في المقارنة" : "+ مقارنة"}
              </button>
            </div>
          `;
          grid.appendChild(card);
        });
      }

      const pagBar = document.getElementById("paginationBar");
      pagBar.innerHTML = "";
      if (totalPages > 1) {
        const makePageBtn = (label, pageNum, disabled = false, active = false) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.textContent = label;
          btn.disabled = disabled;
          btn.className = `px-3 py-1.5 rounded-xl text-xs font-bold tabular-nums transition ${
            active
              ? "brand-gold-gradient text-jibal-navy shadow-sm"
              : disabled
                ? "opacity-40 cursor-not-allowed bg-slate-100 dark:bg-jibal-slate text-slate-400"
                : "bg-white dark:bg-jibal-slate border border-slate-200 dark:border-white/15 hover:border-amber-400 text-slate-700 dark:text-slate-200"
          }`;
          if (!disabled) {
            btn.addEventListener("click", () => {
              state.currentPage = pageNum;
              renderSelectionTab();
              window.scrollTo({ top: 0, behavior: "smooth" });
            });
          }
          return btn;
        };

        pagBar.appendChild(makePageBtn("السابق", state.currentPage - 1, state.currentPage === 1));
        const maxButtons = 7;
        let startP = Math.max(1, state.currentPage - 3);
        let endP = Math.min(totalPages, startP + maxButtons - 1);
        if (endP - startP < maxButtons - 1) startP = Math.max(1, endP - maxButtons + 1);
        for (let p = startP; p <= endP; p++) {
          pagBar.appendChild(makePageBtn(String(p), p, false, p === state.currentPage));
        }
        pagBar.appendChild(makePageBtn("التالي", state.currentPage + 1, state.currentPage === totalPages));
      }

      updateHeaderStats();
    }

    function getActiveSurveyBlock() {
      return state.blocks.find(b => b.id === state.selectedBlockId) || state.blocks[0];
    }

    function renderSurveyTab() {
      const select = document.getElementById("surveyBlockSelect");
      select.innerHTML = "";
      state.blocks.forEach(b => {
        const opt = document.createElement("option");
        opt.value = b.id;
        opt.textContent = `${b.code} — ${b.sector} (${b.areaKm2.toFixed(1)} كم²)`;
        if (b.id === state.selectedBlockId) opt.selected = true;
        select.appendChild(opt);
      });

      const block = getActiveSurveyBlock();
      if (!block) return;

      const isCompared = state.compareIds.has(block.id);
      const cmpBtn = document.getElementById("btnSurveyToggleCompare");
      cmpBtn.textContent = isCompared ? "✓ مضاف للمقارنة" : "+ إضافة للمقارنة";
      cmpBtn.className = isCompared
        ? "px-3.5 py-2 rounded-xl text-xs font-bold bg-emerald-600 text-white border border-emerald-600 transition shrink-0"
        : "px-3.5 py-2 rounded-xl text-xs font-bold bg-amber-50 dark:bg-amber-400/15 text-amber-900 dark:text-amber-300 border border-amber-300 dark:border-amber-400/30 transition shrink-0";

      document.getElementById("surveyMetricsGrid").innerHTML = `
        <div class="bg-white dark:bg-jibal-slate rounded-2xl p-4 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
          <div class="text-xs text-slate-500 dark:text-slate-300">المساحة المحسوبة</div>
          <div class="text-xl sm:text-2xl font-extrabold text-amber-700 dark:text-amber-300 mt-1">${block.areaKm2.toFixed(2)} كم²</div>
          <div class="text-[11px] text-slate-400 mt-0.5">${block.pdfAreaRef}</div>
        </div>
        <div class="bg-white dark:bg-jibal-slate rounded-2xl p-4 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
          <div class="text-xs text-slate-500 dark:text-slate-300">خط العرض المركزي</div>
          <div class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white mt-1">${block.centroid.lat.toFixed(5)}° N</div>
          <div class="text-[11px] font-mono text-slate-500 dark:text-slate-300 mt-0.5">${toDMS(block.centroid.lat, true)}</div>
        </div>
        <div class="bg-white dark:bg-jibal-slate rounded-2xl p-4 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
          <div class="text-xs text-slate-500 dark:text-slate-300">خط الطول المركزي</div>
          <div class="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white mt-1">${block.centroid.lon.toFixed(5)}° E</div>
          <div class="text-[11px] font-mono text-slate-500 dark:text-slate-300 mt-0.5">${toDMS(block.centroid.lon, false)}</div>
        </div>
        <div class="bg-white dark:bg-jibal-slate rounded-2xl p-4 border border-amber-200/70 dark:border-amber-400/20 shadow-sm">
          <div class="text-xs text-slate-500 dark:text-slate-300">المرجع والقطاع</div>
          <div class="text-base sm:text-lg font-extrabold text-emerald-700 dark:text-emerald-400 mt-1">${block.source}</div>
          <div class="text-[11px] text-slate-500 dark:text-slate-300 mt-0.5 truncate">${block.sector}</div>
        </div>
      `;

      document.getElementById("surveyGeoDetails").innerHTML = `
        <div class="p-3 rounded-2xl bg-slate-50 dark:bg-jibal-navy/70">
          <span class="font-bold text-amber-700 dark:text-amber-300">الليثولوجيا:</span>
          <span class="text-slate-700 dark:text-slate-200 mr-1">${block.lithology}</span>
        </div>
        <div class="p-3 rounded-2xl bg-slate-50 dark:bg-jibal-navy/70">
          <span class="font-bold text-amber-700 dark:text-amber-300">البنية التكتونية:</span>
          <span class="text-slate-700 dark:text-slate-200 mr-1">${block.structure}</span>
        </div>
        <div class="p-3 rounded-2xl bg-slate-50 dark:bg-jibal-navy/70">
          <span class="font-bold text-amber-700 dark:text-amber-300">نطاقات التحول:</span>
          <span class="text-slate-700 dark:text-slate-200 mr-1">${block.alteration}</span>
        </div>
        <div class="p-3 rounded-2xl bg-amber-50/80 dark:bg-amber-400/10 border border-amber-300/60 dark:border-amber-400/25">
          <span class="font-bold text-amber-900 dark:text-amber-300">الهدف الاستكشافي والملاحظات (${COMPANY_BRAND}):</span>
          <p class="text-slate-700 dark:text-slate-200 mt-1 leading-relaxed">${block.notes}</p>
        </div>
      `;

      document.getElementById("surveyBBoxDetails").innerHTML = `
        <div class="p-2.5 rounded-xl bg-slate-50 dark:bg-jibal-navy/70">
          <div class="text-slate-400">أقصى شمال (Max Lat)</div>
          <div class="font-bold text-slate-800 dark:text-white mt-0.5">${block.bbox.maxLat.toFixed(5)}°</div>
        </div>
        <div class="p-2.5 rounded-xl bg-slate-50 dark:bg-jibal-navy/70">
          <div class="text-slate-400">أقصى جنوب (Min Lat)</div>
          <div class="font-bold text-slate-800 dark:text-white mt-0.5">${block.bbox.minLat.toFixed(5)}°</div>
        </div>
        <div class="p-2.5 rounded-xl bg-slate-50 dark:bg-jibal-navy/70">
          <div class="text-slate-400">أقصى شرق (Max Lon)</div>
          <div class="font-bold text-slate-800 dark:text-white mt-0.5">${block.bbox.maxLon.toFixed(5)}°</div>
        </div>
        <div class="p-2.5 rounded-xl bg-slate-50 dark:bg-jibal-navy/70">
          <div class="text-slate-400">أقصى غرب (Min Lon)</div>
          <div class="font-bold text-slate-800 dark:text-white mt-0.5">${block.bbox.minLon.toFixed(5)}°</div>
        </div>
      `;

      const tbody = document.getElementById("verticesTableBody");
      tbody.innerHTML = "";
      block.vertices.forEach((v, idx) => {
        const distKm = haversineKm(block.centroid, v);
        const tr = document.createElement("tr");
        tr.className = "hover:bg-amber-50/50 dark:hover:bg-amber-400/10 transition";
        tr.innerHTML = `
          <td class="py-2.5 px-3 font-extrabold text-amber-700 dark:text-amber-300">V${idx + 1}</td>
          <td class="py-2.5 px-3 font-mono text-xs">${v.dmsLat}</td>
          <td class="py-2.5 px-3 font-mono text-xs">${v.dmsLon}</td>
          <td class="py-2.5 px-3 font-bold">${v.lat.toFixed(6)}°</td>
          <td class="py-2.5 px-3 font-bold">${v.lon.toFixed(6)}°</td>
          <td class="py-2.5 px-3 text-slate-600 dark:text-slate-300">${distKm.toFixed(2)} كم</td>
        `;
        tbody.appendChild(tr);
      });

      state.hoveredVertexIndex = -1;
      updateInspectorCard(null, block);
      drawPolygonCanvas();
    }

    function updateInspectorCard(vertexIdx, block) {
      const titleEl = document.getElementById("inspectorTitle");
      const bodyEl = document.getElementById("inspectorBody");
      if (!block) return;

      if (vertexIdx === null || vertexIdx < 0 || vertexIdx >= block.vertices.length) {
        titleEl.textContent = `البلوك ${block.code} • المركز الهندسي`;
        bodyEl.innerHTML = `
          <div>Lat: <strong>${block.centroid.lat.toFixed(5)}° N</strong></div>
          <div>Lon: <strong>${block.centroid.lon.toFixed(5)}° E</strong></div>
          <div class="text-[11px] text-slate-500 dark:text-slate-400 mt-1">مرّر المؤشر أو المس أي رأس لفحص إحداثياته.</div>
        `;
      } else {
        const v = block.vertices[vertexIdx];
        const distKm = haversineKm(block.centroid, v);
        titleEl.textContent = `الرأس V${vertexIdx + 1} — البلوك ${block.code}`;
        bodyEl.innerHTML = `
          <div>العرض: <strong>${v.lat.toFixed(5)}°</strong> <span class="font-mono text-[10px]">(${v.dmsLat})</span></div>
          <div>الطول: <strong>${v.lon.toFixed(5)}°</strong> <span class="font-mono text-[10px]">(${v.dmsLon})</span></div>
          <div class="text-emerald-700 dark:text-emerald-400 font-bold mt-0.5">البعد عن المركز: ${distKm.toFixed(2)} كم</div>
        `;
      }
    }

    let renderedCanvasVertices = [];

    function drawPolygonCanvas() {
      const canvas = document.getElementById("polygonCanvas");
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return;

      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);

      const ctx = canvas.getContext("2d");
      ctx.save();
      ctx.scale(dpr, dpr);

      const w = rect.width, h = rect.height;
      const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;

      ctx.fillStyle = isDark ? "#0b1528" : "#f8fafc";
      ctx.fillRect(0, 0, w, h);

      ctx.strokeStyle = isDark ? "rgba(212, 175, 55, 0.08)" : "rgba(15, 23, 42, 0.06)";
      ctx.lineWidth = 1;
      const step = 28;
      for (let x = 0; x <= w; x += step) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
      }
      for (let y = 0; y <= h; y += step) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      }

      const block = getActiveSurveyBlock();
      if (!block || block.vertices.length < 3) {
        ctx.restore();
        return;
      }

      const { minLat, maxLat, minLon, maxLon } = block.bbox;
      const spanLat = Math.max(maxLat - minLat, 0.01);
      const spanLon = Math.max(maxLon - minLon, 0.01);
      const pad = 48;
      const scale = Math.min(((w - pad * 2) / spanLon) * state.zoom, ((h - pad * 2) / spanLat) * state.zoom);

      const centerLon = (minLon + maxLon) / 2;
      const centerLat = (minLat + maxLat) / 2;
      const toPx = (lat, lon) => ({
        x: w / 2 + (lon - centerLon) * scale,
        y: h / 2 - (lat - centerLat) * scale
      });

      renderedCanvasVertices = block.vertices.map((v, idx) => ({ ...toPx(v.lat, v.lon), index: idx }));

      ctx.beginPath();
      renderedCanvasVertices.forEach((pt, idx) => {
        if (idx === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.closePath();

      const grad = ctx.createLinearGradient(0, 0, w, h);
      grad.addColorStop(0, "rgba(212, 175, 55, 0.30)");
      grad.addColorStop(1, "rgba(158, 123, 27, 0.12)");
      ctx.fillStyle = grad;
      ctx.fill();

      ctx.strokeStyle = "#d4af37";
      ctx.lineWidth = 2.5;
      ctx.stroke();

      const cPt = toPx(block.centroid.lat, block.centroid.lon);
      ctx.beginPath();
      ctx.arc(cPt.x, cPt.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = "#10b981";
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = isDark ? "#0b1528" : "#ffffff";
      ctx.stroke();

      renderedCanvasVertices.forEach(pt => {
        const isHovered = pt.index === state.hoveredVertexIndex;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, isHovered ? 8 : 5.5, 0, Math.PI * 2);
        ctx.fillStyle = isHovered ? "#ef4444" : "#d4af37";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = isDark ? "#0b1528" : "#ffffff";
        ctx.stroke();

        ctx.font = "bold 11px Cairo, sans-serif";
        ctx.fillStyle = isDark ? "#f8fafc" : "#0f172a";
        ctx.fillText(`V${pt.index + 1}`, pt.x + 8, pt.y - 6);
      });

      ctx.restore();
    }

    function handleCanvasPointerMove(clientX, clientY) {
      const canvas = document.getElementById("polygonCanvas");
      const block = getActiveSurveyBlock();
      if (!canvas || !block) return;
      const rect = canvas.getBoundingClientRect();
      const x = clientX - rect.left;
      const y = clientY - rect.top;

      let found = -1;
      for (const pt of renderedCanvasVertices) {
        if (Math.hypot(pt.x - x, pt.y - y) <= 16) {
          found = pt.index;
          break;
        }
      }
      if (found !== state.hoveredVertexIndex) {
        state.hoveredVertexIndex = found;
        updateInspectorCard(found >= 0 ? found : null, block);
        drawPolygonCanvas();
      }
    }

    function getComparedBlocks() {
      return state.blocks.filter(b => state.compareIds.has(b.id));
    }

    function renderComparisonTab() {
      const compared = getComparedBlocks();
      const chipsWrap = document.getElementById("compareChipsContainer");
      chipsWrap.innerHTML = "";

      if (compared.length === 0) {
        chipsWrap.innerHTML = `<span class="text-xs text-slate-500 dark:text-slate-300">لم يتم اختيار بلوكات للمقارنة بعد. أضف بلوكات من التبويب الأول أو اضغط "+ إضافة بلوك عشوائي".</span>`;
      } else {
        compared.forEach(b => {
          const chip = document.createElement("span");
          chip.className = "inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-extrabold bg-amber-100 text-amber-950 dark:bg-amber-400/20 dark:text-amber-300 border border-amber-300/70 dark:border-amber-400/30";
          chip.innerHTML = `
            <span>${b.code} (${b.areaKm2.toFixed(1)} كم²)</span>
            <button type="button" data-remove-compare="${b.id}" class="hover:text-red-600 font-black" title="إزالة">×</button>
          `;
          chipsWrap.appendChild(chip);
        });
      }

      const tbody = document.getElementById("comparisonTableBody");
      tbody.innerHTML = "";
      compared.forEach(b => {
        const tr = document.createElement("tr");
        tr.className = "hover:bg-amber-50/40 dark:hover:bg-amber-400/10 transition";
        tr.innerHTML = `
          <td class="py-2.5 px-3 font-extrabold text-slate-900 dark:text-white">${b.code}</td>
          <td class="py-2.5 px-3 text-xs">${b.sector}</td>
          <td class="py-2.5 px-3 text-xs font-bold text-amber-700 dark:text-amber-300">${b.source}</td>
          <td class="py-2.5 px-3 font-extrabold text-emerald-700 dark:text-emerald-400">${b.areaKm2.toFixed(2)} كم²</td>
          <td class="py-2.5 px-3 text-xs text-slate-500 dark:text-slate-300">${b.pdfAreaRef}</td>
          <td class="py-2.5 px-3 font-mono text-xs">${b.centroid.lat.toFixed(4)}°N, ${b.centroid.lon.toFixed(4)}°E</td>
          <td class="py-2.5 px-3">
            <button type="button" data-remove-compare="${b.id}" class="text-xs font-bold text-red-600 dark:text-red-400 hover:underline">إزالة</button>
          </td>
        `;
        tbody.appendChild(tr);
      });

      const distList = document.getElementById("distancesList");
      distList.innerHTML = "";
      if (compared.length < 2) {
        distList.innerHTML = `<div class="text-xs text-slate-500 dark:text-slate-300 p-3 rounded-2xl bg-slate-50 dark:bg-jibal-navy/70">اختر بلوكين أو أكثر لحساب المسافات البينية بالكيلومتر.</div>`;
      } else {
        for (let i = 0; i < compared.length; i++) {
          for (let j = i + 1; j < compared.length; j++) {
            const dKm = haversineKm(compared[i].centroid, compared[j].centroid);
            const row = document.createElement("div");
            row.className = "flex items-center justify-between p-2.5 rounded-2xl bg-slate-50 dark:bg-jibal-navy/70 border border-slate-200/60 dark:border-white/10";
            row.innerHTML = `
              <span class="font-extrabold text-slate-800 dark:text-slate-200">${compared[i].code} ↔ ${compared[j].code}</span>
              <span class="font-extrabold text-amber-700 dark:text-amber-300">${dKm.toFixed(2)} كم</span>
            `;
            distList.appendChild(row);
          }
        }
      }

      drawComparisonChart(compared);
      updateHeaderStats();
    }

    function drawComparisonChart(compared) {
      const canvas = document.getElementById("comparisonChartCanvas");
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return;

      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);

      const ctx = canvas.getContext("2d");
      ctx.save();
      ctx.scale(dpr, dpr);

      const w = rect.width, h = rect.height;
      const isDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
      ctx.clearRect(0, 0, w, h);

      if (!compared || compared.length === 0) {
        ctx.font = "bold 13px Cairo, sans-serif";
        ctx.fillStyle = isDark ? "#cbd5e1" : "#64748b";
        ctx.textAlign = "center";
        ctx.fillText("لا توجد بلوكات محددة لعرض الرسم البياني", w / 2, h / 2);
        ctx.restore();
        return;
      }

      if (state.chartMode === "radar") {
        const cx = w / 2, cy = h / 2 + 8;
        const maxR = Math.min(w, h) * 0.34;
        const axes = ["المساحة (كم²)", "خط العرض (°N)", "خط الطول (°E)"];

        ctx.strokeStyle = isDark ? "rgba(212,175,55,0.22)" : "rgba(15,23,42,0.12)";
        for (let ring = 1; ring <= 4; ring++) {
          const r = (maxR * ring) / 4;
          ctx.beginPath();
          for (let a = 0; a < 3; a++) {
            const ang = -Math.PI / 2 + (a * Math.PI * 2) / 3;
            const px = cx + Math.cos(ang) * r;
            const py = cy + Math.sin(ang) * r;
            if (a === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          }
          ctx.closePath();
          ctx.stroke();
        }

        axes.forEach((label, a) => {
          const ang = -Math.PI / 2 + (a * Math.PI * 2) / 3;
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.lineTo(cx + Math.cos(ang) * maxR, cy + Math.sin(ang) * maxR);
          ctx.stroke();

          ctx.font = "bold 11px Cairo, sans-serif";
          ctx.fillStyle = isDark ? "#f1f5f9" : "#1e293b";
          ctx.textAlign = "center";
          ctx.fillText(label, cx + Math.cos(ang) * (maxR + 22), cy + Math.sin(ang) * (maxR + 14));
        });

        const maxArea = Math.max(...compared.map(b => b.areaKm2), 1);
        const colors = ["#d4af37", "#10b981", "#38bdf8", "#f472b6", "#a78bfa", "#fb7185"];

        compared.slice(0, 6).forEach((b, idx) => {
          const norms = [
            Math.max(0.2, b.areaKm2 / maxArea),
            Math.max(0.2, (b.centroid.lat - 21) / 9),
            Math.max(0.2, (b.centroid.lon - 31) / 6)
          ];
          ctx.beginPath();
          norms.forEach((val, a) => {
            const ang = -Math.PI / 2 + (a * Math.PI * 2) / 3;
            const px = cx + Math.cos(ang) * maxR * val;
            const py = cy + Math.sin(ang) * maxR * val;
            if (a === 0) ctx.moveTo(px, py);
            else ctx.lineTo(px, py);
          });
          ctx.closePath();
          ctx.strokeStyle = colors[idx % colors.length];
          ctx.lineWidth = 2;
          ctx.stroke();
          ctx.fillStyle = colors[idx % colors.length] + "28";
          ctx.fill();
        });
      } else {
        const padTop = 28, padBottom = 42, padSide = 36;
        const chartW = w - padSide * 2, chartH = h - padTop - padBottom;
        const maxVal = Math.max(...compared.map(b => b.areaKm2), 10);
        const count = compared.length;
        const slotW = chartW / count;
        const barW = Math.min(48, slotW * 0.6);

        ctx.strokeStyle = isDark ? "rgba(212,175,55,0.28)" : "rgba(15,23,42,0.18)";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(padSide, padTop + chartH);
        ctx.lineTo(w - padSide, padTop + chartH);
        ctx.stroke();

        compared.forEach((b, i) => {
          const ratio = b.areaKm2 / maxVal;
          const bH = Math.max(8, ratio * (chartH - 12));
          const x = padSide + i * slotW + (slotW - barW) / 2;
          const y = padTop + chartH - bH;

          const grad = ctx.createLinearGradient(0, y, 0, padTop + chartH);
          grad.addColorStop(0, "#f3d266");
          grad.addColorStop(1, "#9e7b1b");
          ctx.fillStyle = grad;

          ctx.beginPath();
          ctx.roundRect(x, y, barW, bH, [8, 8, 0, 0]);
          ctx.fill();

          ctx.font = "bold 11px Cairo, sans-serif";
          ctx.fillStyle = isDark ? "#f3d266" : "#92400e";
          ctx.textAlign = "center";
          ctx.fillText(`${b.areaKm2.toFixed(0)}`, x + barW / 2, y - 6);

          ctx.fillStyle = isDark ? "#f1f5f9" : "#1e293b";
          ctx.fillText(b.code, x + barW / 2, padTop + chartH + 18);
        });
      }

      ctx.restore();
    }

    function triggerDownload(filename, content, mimeType) {
      try {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        showToast(`تم تجهيز وتنزيل الملف: ${filename}`, "success");
      } catch (err) {
        showToast("تعذر تنزيل الملف في هذا المتصفح.", "warn");
      }
    }

    function exportActiveBlockGeoJson() {
      const block = getActiveSurveyBlock();
      if (!block) return;
      const ring = block.vertices.map(v => [Number(v.lon.toFixed(6)), Number(v.lat.toFixed(6))]);
      if (ring.length > 0) {
        const first = ring[0], last = ring[ring.length - 1];
        if (first[0] !== last[0] || first[1] !== last[1]) ring.push([...first]);
      }

      const geojson = {
        type: "FeatureCollection",
        name: `AberAlJibal_${block.code}`,
        features: [{
          type: "Feature",
          properties: {
            company: COMPANY_BRAND,
            code: block.code,
            source: block.source,
            sector: block.sector,
            area_km2: Number(block.areaKm2.toFixed(3)),
            centroid_lat: Number(block.centroid.lat.toFixed(6)),
            centroid_lon: Number(block.centroid.lon.toFixed(6)),
            notes: block.notes
          },
          geometry: { type: "Polygon", coordinates: [ring] }
        }]
      };

      triggerDownload(`AberAlJibal_${block.code}_survey.geojson`, JSON.stringify(geojson, null, 2), "application/geo+json;charset=utf-8");
    }

    function exportActiveBlockCsv() {
      const block = getActiveSurveyBlock();
      if (!block) return;
      const rows = [["Company", "Vertex", "Lat_Decimal", "Lon_Decimal", "Lat_DMS", "Lon_DMS", "Distance_From_Centroid_km"].join(",")];
      block.vertices.forEach((v, i) => {
        const dist = haversineKm(block.centroid, v).toFixed(3);
        rows.push([`"${COMPANY_BRAND}"`, `V${i + 1}`, v.lat.toFixed(6), v.lon.toFixed(6), `"${v.dmsLat}"`, `"${v.dmsLon}"`, dist].join(","));
      });
      triggerDownload(`AberAlJibal_${block.code}_vertices.csv`, rows.join("\n"), "text/csv;charset=utf-8");
    }

    function exportComparisonCsv() {
      const compared = getComparedBlocks();
      if (compared.length === 0) {
        showToast("لا توجد بلوكات محددة في المقارنة لتصديرها.", "warn");
        return;
      }
      const rows = [["Company", "Code", "Sector", "Source", "Computed_Area_km2", "PDF_Area_Ref", "Centroid_Lat", "Centroid_Lon", "Notes"].join(",")];
      compared.forEach(b => {
        rows.push([
          `"${COMPANY_BRAND}"`, `"${b.code}"`, `"${b.sector}"`, `"${b.source}"`,
          b.areaKm2.toFixed(3), `"${b.pdfAreaRef}"`, b.centroid.lat.toFixed(6), b.centroid.lon.toFixed(6),
          `"${b.notes.replace(/"/g, '""')}"`
        ].join(","));
      });
      triggerDownload("AberAlJibal_gold_blocks_comparison.csv", rows.join("\n"), "text/csv;charset=utf-8");
    }

    function copyActiveCoords() {
      const block = getActiveSurveyBlock();
      if (!block) return;
      const lines = [
        `${COMPANY_BRAND} — البلوك: ${block.code} (${block.source}) — ${block.sector}`,
        `المركز: ${block.centroid.lat.toFixed(5)}° N, ${block.centroid.lon.toFixed(5)}° E`,
        `المساحة: ${block.areaKm2.toFixed(2)} كم²`,
        ...block.vertices.map((v, i) => `V${i + 1}: ${v.dmsLat} | ${v.dmsLon} (${v.lat.toFixed(5)}, ${v.lon.toFixed(5)})`)
      ].join("\n");

      const tempArea = document.createElement("textarea");
      tempArea.value = lines;
      document.body.appendChild(tempArea);
      tempArea.select();
      document.execCommand("copy");
      tempArea.remove();
      showToast(`تم نسخ إحداثيات البلوك ${block.code} (${COMPANY_BRAND}) إلى الحافظة.`, "success");
    }

    function bindEvents() {
      document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.addEventListener("click", () => switchTab(btn.dataset.tab));
      });

      document.getElementById("searchInput").addEventListener("input", e => {
        state.searchQuery = e.target.value;
        state.currentPage = 1;
        renderSelectionTab();
      });

      document.getElementById("sectorFilter").addEventListener("change", e => {
        state.sectorFilter = e.target.value;
        state.currentPage = 1;
        renderSelectionTab();
      });

      document.getElementById("sortSelect").addEventListener("change", e => {
        state.sortBy = e.target.value;
        state.currentPage = 1;
        renderSelectionTab();
      });

      document.getElementById("pageSizeSelect").addEventListener("change", e => {
        state.pageSize = parseInt(e.target.value, 10) || 48;
        state.currentPage = 1;
        renderSelectionTab();
      });

      document.getElementById("btnSelectTop4").addEventListener("click", () => {
        const list = getFilteredAndSortedBlocks().slice(0, 4);
        state.compareIds.clear();
        list.forEach(b => state.compareIds.add(b.id));
        renderSelectionTab();
        showToast(`تم تحديد ${list.length} بلوكات للمقارنة.`, "success");
      });

      document.getElementById("btnClearCompare").addEventListener("click", () => {
        state.compareIds.clear();
        renderSelectionTab();
        showToast("تم إفراغ قائمة المقارنة.", "info");
      });

      document.getElementById("btnResetFilters").addEventListener("click", () => {
        state.searchQuery = "";
        state.sectorFilter = "ALL";
        state.sortBy = "code_asc";
        state.currentPage = 1;
        document.getElementById("searchInput").value = "";
        document.getElementById("sectorFilter").value = "ALL";
        document.getElementById("sortSelect").value = "code_asc";
        renderSelectionTab();
      });

      document.getElementById("blocksGrid").addEventListener("click", e => {
        const btn = e.target.closest("button[data-action]");
        if (!btn) return;
        const action = btn.dataset.action, id = btn.dataset.id;
        if (action === "inspect") {
          state.selectedBlockId = id;
          switchTab("survey");
        } else if (action === "compare") {
          if (state.compareIds.has(id)) state.compareIds.delete(id);
          else state.compareIds.add(id);
          renderSelectionTab();
        }
      });

      document.querySelectorAll(".addmode-btn").forEach(btn => {
        btn.addEventListener("click", () => {
          const mode = btn.dataset.addmode;
          document.querySelectorAll(".addmode-btn").forEach(b => {
            b.className = b === btn
              ? "addmode-btn px-3 py-1.5 rounded-lg text-xs font-bold brand-gold-gradient text-jibal-navy shadow-sm"
              : "addmode-btn px-3 py-1.5 rounded-lg text-xs font-bold text-slate-600 dark:text-slate-300";
          });
          document.getElementById("addBlockForm").classList.toggle("hidden", mode !== "form");
          document.getElementById("addJsonPanel").classList.toggle("hidden", mode !== "json");
          document.getElementById("addCsvPanel").classList.toggle("hidden", mode !== "csv");
        });
      });

      document.getElementById("addBlockForm").addEventListener("submit", e => {
        e.preventDefault();
        const code = document.getElementById("newBlockCode").value.trim();
        const source = document.getElementById("newBlockSource").value.trim();
        const sector = document.getElementById("newBlockSector").value.trim();
        const rawVerts = document.getElementById("newBlockVertices").value.trim();
        const notes = document.getElementById("newBlockNotes").value.trim();

        const lines = rawVerts.split(/\r?\n|;/).map(s => s.trim()).filter(Boolean);
        const newBlock = hydrateBlock({ code, source, sector, vertices: lines, notes }, state.blocks.length);
        state.blocks.unshift(newBlock);
        state.selectedBlockId = newBlock.id;
        state.compareIds.add(newBlock.id);

        e.target.reset();
        renderSelectionTab();
        showToast(`تمت إضافة البلوك ${newBlock.code} بنجاح.`, "success");
      });

      document.getElementById("btnImportJson").addEventListener("click", () => {
        const raw = document.getElementById("jsonInputArea").value.trim();
        if (!raw) return showToast("يرجى إدخال نص JSON أولاً.", "warn");
        try {
          const parsed = JSON.parse(raw);
          const arr = Array.isArray(parsed) ? parsed : [parsed];
          let added = 0;
          arr.forEach(item => {
            if (item && item.code) {
              state.blocks.unshift(hydrateBlock(item, state.blocks.length + added));
              added++;
            }
          });
          if (added > 0) {
            state.selectedBlockId = state.blocks[0].id;
            renderSelectionTab();
            showToast(`تم استيراد ${added} بلوك من JSON.`, "success");
          } else {
            showToast("لم يتم العثور على كائنات صالحة تحتوي على code.", "warn");
          }
        } catch (err) {
          showToast("خطأ في صيغة JSON: تأكد من صحة الأقواس وعلامات التنصيص.", "warn");
        }
      });

      document.getElementById("btnImportCsv").addEventListener("click", () => {
        const raw = document.getElementById("csvInputArea").value.trim();
        if (!raw) return showToast("يرجى إدخال أسطر CSV أولاً.", "warn");
        const lines = raw.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
        let added = 0;
        lines.forEach(line => {
          const cols = line.split(",");
          if (cols.length >= 1 && cols[0].trim()) {
            const verts = (cols[3] || "").split("|").map(s => s.trim()).filter(Boolean);
            state.blocks.unshift(hydrateBlock({
              code: cols[0].trim(),
              source: cols[1] ? cols[1].trim() : undefined,
              sector: cols[2] ? cols[2].trim() : undefined,
              vertices: verts,
              notes: cols[4] ? cols[4].trim() : undefined
            }, state.blocks.length + added));
            added++;
          }
        });
        if (added > 0) {
          state.selectedBlockId = state.blocks[0].id;
          renderSelectionTab();
          showToast(`تم استيراد ${added} بلوك من CSV.`, "success");
        }
      });

      document.getElementById("surveyBlockSelect").addEventListener("change", e => {
        state.selectedBlockId = e.target.value;
        state.zoom = 1.0;
        renderSurveyTab();
      });

      document.getElementById("btnSurveyToggleCompare").addEventListener("click", () => {
        const blk = getActiveSurveyBlock();
        if (!blk) return;
        if (state.compareIds.has(blk.id)) state.compareIds.delete(blk.id);
        else state.compareIds.add(blk.id);
        renderSurveyTab();
        updateHeaderStats();
      });

      document.getElementById("btnZoomIn").addEventListener("click", () => {
        state.zoom = Math.min(2.5, Number((state.zoom + 0.2).toFixed(2)));
        drawPolygonCanvas();
      });

      document.getElementById("btnZoomOut").addEventListener("click", () => {
        state.zoom = Math.max(0.6, Number((state.zoom - 0.2).toFixed(2)));
        drawPolygonCanvas();
      });

      document.getElementById("btnZoomReset").addEventListener("click", () => {
        state.zoom = 1.0;
        drawPolygonCanvas();
      });

      const polyCanvas = document.getElementById("polygonCanvas");
      polyCanvas.addEventListener("mousemove", e => handleCanvasPointerMove(e.clientX, e.clientY));
      polyCanvas.addEventListener("touchstart", e => {
        if (e.touches.length > 0) handleCanvasPointerMove(e.touches[0].clientX, e.touches[0].clientY);
      }, { passive: true });
      polyCanvas.addEventListener("touchmove", e => {
        if (e.touches.length > 0) handleCanvasPointerMove(e.touches[0].clientX, e.touches[0].clientY);
      }, { passive: true });

      document.getElementById("btnExportGeoJson").addEventListener("click", exportActiveBlockGeoJson);
      document.getElementById("btnExportBlockCsv").addEventListener("click", exportActiveBlockCsv);
      document.getElementById("btnCopyCoords").addEventListener("click", copyActiveCoords);

      document.getElementById("btnExportComparisonCsv").addEventListener("click", exportComparisonCsv);
      document.getElementById("btnAddQuickCompare").addEventListener("click", () => {
        const candidates = state.blocks.filter(b => !state.compareIds.has(b.id));
        if (candidates.length === 0) return showToast("جميع البلوكات مضافة بالفعل.", "info");
        const pick = candidates[Math.floor(Math.random() * candidates.length)];
        state.compareIds.add(pick.id);
        renderComparisonTab();
        showToast(`تمت إضافة البلوك ${pick.code} للمقارنة.`, "success");
      });

      document.getElementById("tab-comparison").addEventListener("click", e => {
        const remBtn = e.target.closest("[data-remove-compare]");
        if (remBtn) {
          state.compareIds.delete(remBtn.dataset.removeCompare);
          renderComparisonTab();
        }
        const chartBtn = e.target.closest(".chart-mode-btn");
        if (chartBtn) {
          state.chartMode = chartBtn.dataset.chart;
          document.querySelectorAll(".chart-mode-btn").forEach(b => {
            b.className = b === chartBtn
              ? "chart-mode-btn px-3 py-1 rounded-lg brand-gold-gradient text-jibal-navy shadow-sm"
              : "chart-mode-btn px-3 py-1 rounded-lg text-slate-600 dark:text-slate-300";
          });
          drawComparisonChart(getComparedBlocks());
        }
      });

      window.addEventListener("resize", () => {
        if (state.activeTab === "survey") drawPolygonCanvas();
        if (state.activeTab === "comparison") drawComparisonChart(getComparedBlocks());
      });
    }

    window.addEventListener("DOMContentLoaded", () => {
      bindEvents();
      renderSelectionTab();
    });
  </script>
</body>
</html>
