<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>منصة المسح الجيولوجي ومقارنة البلوكات — عبر الجبال للتعدين</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js"></script>
  <style>
    :root {
      --bg: #f6f7f9;
      --surface: #ffffff;
      --surface-alt: #f0f2f6;
      --text: #16181d;
      --muted: #5c6370;
      --border: #dfe3ec;
      --gold: #b8860b;
      --gold-dark: #8c6506;
      --gold-soft: #fdf8eb;
      --blue: #1d4ed8;
      --blue-soft: #eff6ff;
      --emerald: #047857;
      --emerald-soft: #ecfdf5;
      --danger: #b91c1c;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

    body {
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
    }

    header {
      background: var(--surface);
      border-bottom: 2px solid var(--gold);
      padding: 14px 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 1000;
      box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand-badge {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      background: linear-gradient(135deg, #d4af37, #8c6506);
      color: #fff;
      display: grid;
      place-items: center;
      font-weight: 800;
      font-size: 16px;
      box-shadow: 0 2px 6px rgba(184, 134, 11, 0.3);
    }

    .brand h1 {
      font-size: 17px;
      font-weight: 800;
      color: var(--text);
    }

    .brand p {
      font-size: 12px;
      color: var(--muted);
    }

    .header-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s ease;
    }

    .btn:hover { background: var(--surface-alt); }

    .btn-gold {
      background: linear-gradient(135deg, #c59b27, #8c6506);
      color: #fff;
      border-color: #8c6506;
    }

    .btn-gold:hover { filter: brightness(1.05); }

    .btn-emerald {
      background: var(--emerald);
      color: #fff;
      border-color: var(--emerald);
    }

    .btn-emerald:hover { filter: brightness(1.06); }

    .btn-outline-active {
      background: var(--gold-soft);
      border-color: var(--gold);
      color: var(--gold-dark);
    }

    .container {
      max-width: 1380px;
      margin: 18px auto;
      padding: 0 20px 40px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.03);
    }

    .selector-bar {
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 14px;
      align-items: center;
    }

    @media (max-width: 820px) {
      .selector-bar { grid-template-columns: 1fr; }
    }

    .mode-switch {
      display: inline-flex;
      background: var(--surface-alt);
      padding: 4px;
      border-radius: 10px;
      border: 1px solid var(--border);
      gap: 4px;
    }

    .mode-btn {
      border: none;
      background: transparent;
      padding: 7px 14px;
      border-radius: 7px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      color: var(--muted);
    }

    .mode-btn.active {
      background: var(--surface);
      color: var(--gold-dark);
      box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    .picker-wrapper {
      position: relative;
    }

    .picker-trigger {
      width: 100%;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-radius: 10px;
      padding: 10px 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      cursor: pointer;
      font-size: 14px;
      font-weight: 700;
      color: var(--text);
      text-align: right;
    }

    .picker-trigger:hover, .picker-trigger.open {
      border-color: var(--gold);
      background: var(--gold-soft);
    }

    .selected-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
    }

    .chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 800;
    }

    .chip-a { background: var(--gold-soft); color: var(--gold-dark); border: 1px solid #e3c265; }
    .chip-b { background: var(--blue-soft); color: var(--blue); border: 1px solid #93c5fd; }

    .chip button {
      background: none;
      border: none;
      font-weight: 900;
      cursor: pointer;
      color: inherit;
      font-size: 13px;
      line-height: 1;
    }

    .dropdown-panel {
      display: none;
      position: absolute;
      top: calc(100% + 6px);
      left: 0;
      right: 0;
      background: var(--surface);
      border: 1.5px solid var(--gold);
      border-radius: 12px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.14);
      z-index: 1200;
      overflow: hidden;
    }

    .dropdown-panel.open { display: block; }

    .dropdown-search {
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      background: var(--surface-alt);
      display: flex;
      gap: 8px;
      align-items: center;
    }

    .dropdown-search input {
      width: 100%;
      padding: 8px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 13px;
      outline: none;
      background: var(--surface);
    }

    .dropdown-search input:focus { border-color: var(--gold); }

    .blocks-grid-list {
      max-height: 290px;
      overflow-y: auto;
      padding: 10px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(135px, 1fr));
      gap: 8px;
    }

    .block-item-btn {
      border: 1px solid var(--border);
      background: var(--surface);
      border-radius: 8px;
      padding: 8px 10px;
      text-align: right;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 2px;
      transition: all 0.12s ease;
    }

    .block-item-btn:hover {
      border-color: var(--gold);
      background: var(--gold-soft);
    }

    .block-item-btn.active-a {
      border-color: var(--gold-dark);
      background: #fef3c7;
      box-shadow: inset 0 0 0 1px var(--gold-dark);
    }

    .block-item-btn.active-b {
      border-color: var(--blue);
      background: var(--blue-soft);
      box-shadow: inset 0 0 0 1px var(--blue);
    }

    .block-item-id { font-weight: 800; font-size: 13px; color: var(--text); }
    .block-item-meta { font-size: 11px; color: var(--muted); }

    #map {
      height: 490px;
      width: 100%;
      border-radius: 10px;
      border: 1px solid var(--border);
      z-index: 1;
    }

    .map-legend {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      margin-top: 10px;
      font-size: 12px;
      color: var(--muted);
      align-items: center;
      justify-content: space-between;
    }

    .legend-items { display: flex; flex-wrap: wrap; gap: 14px; }
    .legend-dot {
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 3px;
      margin-left: 5px;
      vertical-align: middle;
    }

    .section-title {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 14px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }

    .section-title h2 {
      font-size: 16px;
      font-weight: 800;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .pipeline-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
      margin-bottom: 16px;
    }

    @media (max-width: 960px) {
      .pipeline-grid { grid-template-columns: 1fr; }
    }

    .stage-box {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      background: var(--surface);
    }

    .stage-tag {
      display: inline-block;
      font-size: 11px;
      font-weight: 800;
      padding: 2px 8px;
      border-radius: 6px;
      margin-bottom: 8px;
    }

    .tag-img { background: #fef3c7; color: #92400e; }
    .tag-gis { background: #dbeafe; color: #1e40af; }
    .tag-gem { background: #d1fae5; color: #065f46; }

    .stage-box h3 { font-size: 14px; font-weight: 800; margin-bottom: 6px; }
    .stage-box p, .stage-box ul { font-size: 13px; color: var(--text); }
    .stage-box ul { padding-right: 18px; margin-top: 4px; }

    .comparison-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
      margin-top: 8px;
    }

    .comparison-table th, .comparison-table td {
      border: 1px solid var(--border);
      padding: 9px 12px;
      text-align: right;
    }

    .comparison-table th {
      background: var(--surface-alt);
      font-weight: 800;
    }

    .gemini-summary-box {
      background: linear-gradient(135deg, #f8fafc, #ecfdf5);
      border: 1px solid #a7f3d0;
      border-right: 4px solid var(--emerald);
      border-radius: 10px;
      padding: 14px 16px;
      margin-top: 12px;
    }

    .gemini-summary-box h4 {
      font-size: 14px;
      font-weight: 800;
      color: var(--emerald);
      margin-bottom: 6px;
    }

    .field-inputs-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 10px;
      margin-top: 10px;
    }

    .field-inputs-grid label {
      display: block;
      font-size: 12px;
      font-weight: 700;
      color: var(--muted);
      margin-bottom: 4px;
    }

    .field-inputs-grid input {
      width: 100%;
      padding: 7px 10px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 12.5px;
    }

    .muted-note { font-size: 12px; color: var(--muted); }
  </style>
</head>
<body>

  <header>
    <div class="brand">
      <div class="brand-badge">CG</div>
      <div>
        <h1>منصة المسح الجيولوجي ومقارنة البلوكات</h1>
        <p>شركة عبر الجبال للتعدين — قاعدة بيانات البلوكات (267 بلوك) ومخرجات PDF + KML</p>
      </div>
    </div>
    <div class="header-actions">
      <button class="btn btn-gold" onclick="downloadPDF()">📄 تحميل تقرير PDF</button>
      <button class="btn btn-emerald" onclick="downloadKML()">🛰️ تحميل ملف KML</button>
    </div>
  </header>

  <div class="container" id="report-root">
    <!-- شريط اختيار البلوكات والمقارنة -->
    <section class="card">
      <div class="selector-bar">
        <div class="mode-switch" role="group" aria-label="وضع الاختيار">
          <button class="mode-btn active" id="mode-single" onclick="setMode('single')">اختيار بلوك واحد</button>
          <button class="mode-btn" id="mode-compare" onclick="setMode('compare')">مقارنة بلوكين</button>
        </div>

        <div class="picker-wrapper">
          <button class="picker-trigger" id="picker-btn" type="button" onclick="toggleDropdown()">
            <span id="picker-label">اختر بلوكاً من القائمة (267 بلوك متاح)</span>
            <span>▼</span>
          </button>

          <div class="dropdown-panel" id="dropdown-panel">
            <div class="dropdown-search">
              <input type="text" id="block-search" placeholder="ابحث برمز البلوك (مثال: Fh65, Dc69, Ca77)..." oninput="renderBlockList()" />
              <button class="btn" type="button" onclick="clearSelection()">تفريغ</button>
            </div>
            <div class="blocks-grid-list" id="blocks-grid-list"></div>
          </div>
        </div>

        <div class="selected-chips" id="selected-chips"></div>
      </div>
    </section>

    <!-- الخريطة التفاعلية -->
    <section class="card">
      <div class="section-title">
        <h2>🗺️ خريطة البلوكات والحدود المساحية</h2>
        <span class="muted-note" id="map-focus-info">اضغط على أي مربع على الخريطة أو اختر من القائمة للتركيز والمقارنة</span>
      </div>
      <div id="map"></div>
      <div class="map-legend">
        <div class="legend-items">
          <span><i class="legend-dot" style="background:#94a3b8;opacity:0.45;"></i>جميع البلوكات (267)</span>
          <span><i class="legend-dot" style="background:#d97706;"></i>البلوك الأساسي (1)</span>
          <span><i class="legend-dot" style="background:#2563eb;"></i>البلوك المقارن (2)</span>
          <span><i class="legend-dot" style="background:#10b981;"></i>نقاط كوارتز / مسارات KML</span>
        </div>
        <span class="muted-note">نظام الإحداثيات: WGS84 (درجات عشرية / DMS)</span>
      </div>
    </section>

    <!-- قسم المسح الجيولوجي: تحليل الصور -> GIS -> تقرير Gemini -->
    <section class="card" id="geology-section">
      <div class="section-title">
        <h2>🪨 تقرير المسح الجيولوجي والتحليل المكاني</h2>
        <span class="muted-note" id="report-timestamp">محدّث تلقائياً حسب البلوك المختار</span>
      </div>

      <!-- 3 مراحل متتابعة: تحليل الصور -> GIS -> Gemini -->
      <div class="pipeline-grid">
        <div class="stage-box">
          <span class="stage-tag tag-img">1. تحليل الصور (Image Analysis)</span>
          <h3>قراءة السمات الطيفية والتركيبية</h3>
          <div id="stage-image-content"></div>
        </div>

        <div class="stage-box">
          <span class="stage-tag tag-gis">2. تقرير نظام GIS (GIS Report)</span>
          <h3>البيانات المكانية والحدود والمركز</h3>
          <div id="stage-gis-content"></div>
        </div>

        <div class="stage-box">
          <span class="stage-tag tag-gem">3. إعداد طبقات KML الميدانية</span>
          <h3>نقاط الكوارتز، خطوط الحفر، والمداخل/المخارج</h3>
          <p class="muted-note">يمكنك تعديل الإحداثيات أدناه لتضمينها بدقة في ملف KML والتقرير PDF:</p>
          <div class="field-inputs-grid">
            <div>
              <label>نقطة كوارتز رئيسية (Lat, Lon)</label>
              <input type="text" id="inp-quartz" value="27.950000, 33.062500" onchange="refreshMapOverlays()" />
            </div>
            <div>
              <label>خط حفر/خندق (Lat1,Lon1 -> Lat2,Lon2)</label>
              <input type="text" id="inp-trench" value="27.945000,33.050000 -> 27.960000,33.080000" onchange="refreshMapOverlays()" />
            </div>
            <div>
              <label>مدخل ومخرج الموقع (Entry -> Exit)</label>
              <input type="text" id="inp-access" value="27.920000,33.020000 -> 27.980000,33.110000" onchange="refreshMapOverlays()" />
            </div>
          </div>
        </div>
      </div>

      <!-- جدول مقارنة البلوك أو البلوكين -->
      <div id="comparison-container"></div>

      <!-- التقرير الختامي المختصر من Gemini -->
      <div class="gemini-summary-box">
        <h4>✨ خلاصة Gemini الجيولوجية والتنفيذية (مختصرة واحترافية)</h4>
        <p id="gemini-summary-text"></p>
      </div>
    </section>
  </div>

  <script>
    const GOLD_BLOCKS = [{"id":"Fh65","area":138,"ore":"gold","coords":[[28.0,33.125],[27.875,33.125],[27.875003,33.116667],[27.9,33.116667],[27.900116,33.0],[28.0,33.0],[28.0,33.125]],"center":[27.935731,33.086905],"bounds":[[27.875,33.0],[28.0,33.125]]},{"id":"Fg62","area":125,"ore":"gold","coords":[[27.750011,32.716667],[27.75,32.625],[27.875,32.625],[27.875011,32.716667],[27.750011,32.716667]],"center":[27.800007,32.68],"bounds":[[27.75,32.625],[27.875011,32.716667]]},{"id":"Dc69","area":174,"ore":"gold","coords":[[25.375,33.5],[25.375,33.625],[25.25,33.625],[25.25,33.5],[25.375,33.5]],"center":[25.325,33.55],"bounds":[[25.25,33.5],[25.375,33.625]]},{"id":"Fe66","area":171,"ore":"gold","coords":[[27.625,33.125],[27.625,33.25],[27.5,33.25],[27.5,33.125],[27.625,33.125]],"center":[27.575,33.175],"bounds":[[27.5,33.125],[27.625,33.25]]},{"id":"Ff64","area":103,"ore":"gold","coords":[[27.625,33.0],[27.625,32.875],[27.700135,32.875],[27.700117,33.0],[27.625,33.0]],"center":[27.65505,32.95],"bounds":[[27.625,32.875],[27.700135,33.0]]},{"id":"Ff62","area":152,"ore":"gold","coords":[[27.750011,32.716667],[27.7,32.716667],[27.700043,32.75],[27.625,32.75],[27.625,32.625],[27.75,32.625],[27.750011,32.716667]],"center":[27.700009,32.7],"bounds":[[27.625,32.625],[27.750011,32.75]]},{"id":"Fc68","area":171,"ore":"gold","coords":[[27.375,33.375],[27.375,33.5],[27.25,33.5],[27.25,33.375],[27.375,33.375]],"center":[27.325,33.425],"bounds":[[27.25,33.375],[27.375,33.5]]},{"id":"Fc65","area":171,"ore":"gold","coords":[[27.375,33.0],[27.375,33.125],[27.25,33.125],[27.25,33.0],[27.375,33.0]],"center":[27.325,33.05],"bounds":[[27.25,33.0],[27.375,33.125]]},{"id":"Fd63","area":171,"ore":"gold","coords":[[27.375,32.875],[27.375,32.75],[27.5,32.75],[27.5,32.875],[27.375,32.875]],"center":[27.425,32.825],"bounds":[[27.375,32.75],[27.5,32.875]]},{"id":"Fa70","area":172,"ore":"gold","coords":[[27.125,33.625],[27.125,33.75],[27.0,33.75],[27.0,33.625],[27.125,33.625]],"center":[27.075,33.675],"bounds":[[27.0,33.625],[27.125,33.75]]},{"id":"Fb68","area":171,"ore":"gold","coords":[[27.125,33.5],[27.125,33.375],[27.25,33.375],[27.25,33.5],[27.125,33.5]],"center":[27.175,33.45],"bounds":[[27.125,33.375],[27.25,33.5]]},{"id":"Fa65","area":172,"ore":"gold","coords":[[27.125,33.0],[27.125,33.125],[27.0,33.125],[27.0,33.0],[27.125,33.0]],"center":[27.075,33.05],"bounds":[[27.0,33.0],[27.125,33.125]]},{"id":"Eg70","area":172,"ore":"gold","coords":[[26.875,33.625],[26.875,33.75],[26.75,33.75],[26.75,33.625],[26.875,33.625]],"center":[26.825,33.675],"bounds":[[26.75,33.625],[26.875,33.75]]},{"id":"Eh68","area":172,"ore":"gold","coords":[[26.875,33.5],[26.875,33.375],[27.0,33.375],[27.0,33.5],[26.875,33.5]],"center":[26.925,33.45],"bounds":[[26.875,33.375],[27.0,33.5]]},{"id":"Ef69","area":172,"ore":"gold","coords":[[26.625,33.625],[26.625,33.5],[26.75,33.5],[26.75,33.625],[26.625,33.625]],"center":[26.675,33.575],"bounds":[[26.625,33.5],[26.75,33.625]]},{"id":"Ec71","area":173,"ore":"gold","coords":[[26.375,33.75],[26.375,33.875],[26.25,33.875],[26.25,33.75],[26.375,33.75]],"center":[26.325,33.8],"bounds":[[26.25,33.75],[26.375,33.875]]},{"id":"Ea72","area":173,"ore":"gold","coords":[[26.125,33.875],[26.125,34.0],[26.0,34.0],[26.0,33.875],[26.125,33.875]],"center":[26.075,33.925],"bounds":[[26.0,33.875],[26.125,34.0]]},{"id":"Ea68","area":159,"ore":"gold","coords":[[26.125,33.375],[26.125,33.45],[26.1,33.45],[26.1,33.5],[26.0,33.5],[26.0,33.375],[26.125,33.375]],"center":[26.082143,33.432143],"bounds":[[26.0,33.375],[26.125,33.5]]},{"id":"Ca77","area":176,"ore":"gold","coords":[[24.125,34.5],[24.125,34.625],[24.0,34.625],[24.0,34.5],[24.125,34.5]],"center":[24.075,34.55],"bounds":[[24.0,34.5],[24.125,34.625]]},{"id":"Ca75","area":176,"ore":"gold","coords":[[24.125,34.25],[24.125,34.375],[24.0,34.375],[24.0,34.25],[24.125,34.25]],"center":[24.075,34.3],"bounds":[[24.0,34.25],[24.125,34.375]]},{"id":"Cb73","area":176,"ore":"gold","coords":[[24.125,34.125],[24.125,34.0],[24.25,34.0],[24.25,34.125],[24.125,34.125]],"center":[24.175,34.075],"bounds":[[24.125,34.0],[24.25,34.125]]},{"id":"De75","area":174,"ore":"gold","coords":[[25.625,34.25],[25.625,34.375],[25.5,34.375],[25.5,34.25],[25.625,34.25]],"center":[25.575,34.3],"bounds":[[25.5,34.25],[25.625,34.375]]},{"id":"Df70","area":174,"ore":"gold","coords":[[25.625,33.75],[25.625,33.625],[25.75,33.625],[25.75,33.75],[25.625,33.75]],"center":[25.675,33.7],"bounds":[[25.625,33.625],[25.75,33.75]]},{"id":"Db76","area":174,"ore":"gold","coords":[[25.159455,34.375],[25.25,34.375],[25.25,34.5],[25.125,34.5],[25.125007,34.392621],[25.125,34.375],[25.159455,34.375]],"center":[25.17056,34.413232],"bounds":[[25.125,34.375],[25.25,34.5]]},{"id":"Cg71","area":175,"ore":"gold","coords":[[24.875,33.75],[24.875,33.875],[24.75,33.875],[24.75,33.75],[24.875,33.75]],"center":[24.825,33.8],"bounds":[[24.75,33.75],[24.875,33.875]]},{"id":"Ch70","area":175,"ore":"gold","coords":[[24.875,33.75],[24.875,33.625],[25.0,33.625],[25.0,33.75],[24.875,33.75]],"center":[24.925,33.7],"bounds":[[24.875,33.625],[25.0,33.75]]},{"id":"Ce77","area":175,"ore":"gold","coords":[[24.625,34.5],[24.625,34.625],[24.5,34.625],[24.5,34.5],[24.625,34.5]],"center":[24.575,34.55],"bounds":[[24.5,34.5],[24.625,34.625]]},{"id":"Cf76","area":175,"ore":"gold","coords":[[24.625,34.5],[24.625,34.375],[24.75,34.375],[24.75,34.5],[24.625,34.5]],"center":[24.675,34.45],"bounds":[[24.625,34.375],[24.75,34.5]]},{"id":"Ce71","area":175,"ore":"gold","coords":[[24.625,33.75],[24.625,33.875],[24.5,33.875],[24.5,33.75],[24.625,33.75]],"center":[24.575,33.8],"bounds":[[24.5,33.75],[24.625,33.875]]},{"id":"Ce70","area":175,"ore":"gold","coords":[[24.625,33.625],[24.625,33.75],[24.5,33.75],[24.5,33.625],[24.625,33.625]],"center":[24.575,33.675],"bounds":[[24.5,33.625],[24.625,33.75]]},{"id":"Cd77","area":175,"ore":"gold","coords":[[24.375,34.625],[24.375,34.5],[24.5,34.5],[24.5,34.625],[24.375,34.625]],"center":[24.425,34.575],"bounds":[[24.375,34.5],[24.5,34.625]]},{"id":"Cc76","area":176,"ore":"gold","coords":[[24.375,34.375],[24.375,34.5],[24.25,34.5],[24.25,34.375],[24.375,34.375]],"center":[24.325,34.425],"bounds":[[24.25,34.375],[24.375,34.5]]},{"id":"Cc73","area":176,"ore":"gold","coords":[[24.375,34.0],[24.375,34.125],[24.25,34.125],[24.25,34.0],[24.375,34.0]],"center":[24.325,34.05],"bounds":[[24.25,34.0],[24.375,34.125]]},{"id":"Cc71","area":176,"ore":"gold","coords":[[24.375,33.75],[24.375,33.875],[24.25,33.875],[24.25,33.75],[24.375,33.75]],"center":[24.325,33.8],"bounds":[[24.25,33.75],[24.375,33.875]]},{"id":"Cd70","area":175,"ore":"gold","coords":[[24.375,33.75],[24.375,33.625],[24.5,33.625],[24.5,33.75],[24.375,33.75]],"center":[24.425,33.7],"bounds":[[24.375,33.625],[24.5,33.75]]},{"id":"Ca72","area":176,"ore":"gold","coords":[[24.125,33.875],[24.125,34.0],[24.0,34.0],[24.0,33.875],[24.125,33.875]],"center":[24.075,33.925],"bounds":[[24.0,33.875],[24.125,34.0]]},{"id":"Bg83","area":176,"ore":"gold","coords":[[23.875,35.25],[23.875,35.375],[23.75,35.375],[23.75,35.25],[23.875,35.25]],"center":[23.825,35.3],"bounds":[[23.75,35.25],[23.875,35.375]]},{"id":"Bg81","area":176,"ore":"gold","coords":[[23.875,35.0],[23.875,35.125],[23.75,35.125],[23.75,35.0],[23.875,35.0]],"center":[23.825,35.05],"bounds":[[23.75,35.0],[23.875,35.125]]},{"id":"Bg79","area":176,"ore":"gold","coords":[[23.875,34.75],[23.875,34.875],[23.75,34.875],[23.75,34.75],[23.875,34.75]],"center":[23.825,34.8],"bounds":[[23.75,34.75],[23.875,34.875]]},{"id":"Bh77","area":176,"ore":"gold","coords":[[23.875,34.625],[23.875,34.5],[24.0,34.5],[24.0,34.625],[23.875,34.625]],"center":[23.925,34.575],"bounds":[[23.875,34.5],[24.0,34.625]]},{"id":"Bh75","area":176,"ore":"gold","coords":[[23.875,34.375],[23.875,34.25],[24.0,34.25],[24.0,34.375],[23.875,34.375]],"center":[23.925,34.325],"bounds":[[23.875,34.25],[24.0,34.375]]},{"id":"Bg73","area":176,"ore":"gold","coords":[[23.875,34.0],[23.875,34.125],[23.75,34.125],[23.75,34.0],[23.875,34.0]],"center":[23.825,34.05],"bounds":[[23.75,34.0],[23.875,34.125]]},{"id":"Bh72","area":176,"ore":"gold","coords":[[23.875,34.0],[23.875,33.875],[24.0,33.875],[24.0,34.0],[23.875,34.0]],"center":[23.925,33.95],"bounds":[[23.875,33.875],[24.0,34.0]]},{"id":"Be83","area":177,"ore":"gold","coords":[[23.625,35.25],[23.625,35.375],[23.5,35.375],[23.5,35.25],[23.625,35.25]],"center":[23.575,35.3],"bounds":[[23.5,35.25],[23.625,35.375]]},{"id":"Bf79","area":177,"ore":"gold","coords":[[23.625,34.875],[23.625,34.75],[23.75,34.75],[23.75,34.875],[23.625,34.875]],"center":[23.675,34.825],"bounds":[[23.625,34.75],[23.75,34.875]]},{"id":"Bf77","area":176,"ore":"gold","coords":[[23.625,34.625],[23.625,34.5],[23.75,34.5],[23.75,34.625],[23.625,34.625]],"center":[23.675,34.575],"bounds":[[23.625,34.5],[23.75,34.625]]},{"id":"Be75","area":177,"ore":"gold","coords":[[23.625,34.25],[23.625,34.375],[23.5,34.375],[23.5,34.25],[23.625,34.25]],"center":[23.575,34.3],"bounds":[[23.5,34.25],[23.625,34.375]]},{"id":"Be73","area":177,"ore":"gold","coords":[[23.625,34.0],[23.625,34.125],[23.5,34.125],[23.5,34.0],[23.625,34.0]],"center":[23.575,34.05],"bounds":[[23.5,34.0],[23.625,34.125]]},{"id":"Bf71","area":176,"ore":"gold","coords":[[23.625,33.875],[23.625,33.75],[23.75,33.75],[23.75,33.875],[23.625,33.875]],"center":[23.675,33.825],"bounds":[[23.625,33.75],[23.75,33.875]]},{"id":"Bd83","area":177,"ore":"gold","coords":[[23.375,35.375],[23.375,35.25],[23.5,35.25],[23.5,35.375],[23.375,35.375]],"center":[23.425,35.325],"bounds":[[23.375,35.25],[23.5,35.375]]},{"id":"Bc81","area":177,"ore":"gold","coords":[[23.375,35.0],[23.375,35.125],[23.25,35.125],[23.25,35.0],[23.375,35.0]],"center":[23.325,35.05],"bounds":[[23.25,35.0],[23.375,35.125]]},{"id":"Bc80","area":177,"ore":"gold","coords":[[23.375,34.875],[23.375,35.0],[23.25,35.0],[23.25,34.875],[23.375,34.875]],"center":[23.325,34.925],"bounds":[[23.25,34.875],[23.375,35.0]]},{"id":"Bd78","area":177,"ore":"gold","coords":[[23.375,34.75],[23.375,34.625],[23.5,34.625],[23.5,34.75],[23.375,34.75]],"center":[23.425,34.7],"bounds":[[23.375,34.625],[23.5,34.75]]},{"id":"Bc76","area":177,"ore":"gold","coords":[[23.375,34.375],[23.375,34.5],[23.25,34.5],[23.25,34.375],[23.375,34.375]],"center":[23.325,34.425],"bounds":[[23.25,34.375],[23.375,34.5]]},{"id":"Bd71","area":177,"ore":"gold","coords":[[23.375,33.875],[23.375,33.75],[23.5,33.75],[23.5,33.875],[23.375,33.875]],"center":[23.425,33.825],"bounds":[[23.375,33.75],[23.5,33.875]]},{"id":"Bb80","area":177,"ore":"gold","coords":[[23.125,35.0],[23.125,34.875],[23.25,34.875],[23.25,35.0],[23.125,35.0]],"center":[23.175,34.95],"bounds":[[23.125,34.875],[23.25,35.0]]},{"id":"Bb78","area":177,"ore":"gold","coords":[[23.125,34.75],[23.125,34.625],[23.25,34.625],[23.25,34.75],[23.125,34.75]],"center":[23.175,34.7],"bounds":[[23.125,34.625],[23.25,34.75]]},{"id":"Bb76","area":177,"ore":"gold","coords":[[23.125,34.5],[23.125,34.375],[23.25,34.375],[23.25,34.5],[23.125,34.5]],"center":[23.175,34.45],"bounds":[[23.125,34.375],[23.25,34.5]]},{"id":"Fe63","area":171,"ore":"gold","coords":[[27.625,32.75],[27.625,32.875],[27.5,32.875],[27.5,32.75],[27.625,32.75]],"center":[27.575,32.8],"bounds":[[27.5,32.75],[27.625,32.875]]},{"id":"Fc64","area":171,"ore":"gold","coords":[[27.375,32.875],[27.375,33.0],[27.25,33.0],[27.25,32.875],[27.375,32.875]],"center":[27.325,32.925],"bounds":[[27.25,32.875],[27.375,33.0]]},{"id":"Fh66","area":170,"ore":"gold","coords":[[27.875,33.25],[27.875,33.125],[28.0,33.125],[28.0,33.25],[27.875,33.25]],"center":[27.925,33.2],"bounds":[[27.875,33.125],[28.0,33.25]]},{"id":"Fe65","area":171,"ore":"gold","coords":[[27.625,33.0],[27.625,33.125],[27.5,33.125],[27.5,33.0],[27.625,33.0]],"center":[27.575,33.05],"bounds":[[27.5,33.0],[27.625,33.125]]},{"id":"Fd66","area":171,"ore":"gold","coords":[[27.375,33.25],[27.375,33.125],[27.5,33.125],[27.5,33.25],[27.375,33.25]],"center":[27.425,33.2],"bounds":[[27.375,33.125],[27.5,33.25]]},{"id":"Fa66","area":172,"ore":"gold","coords":[[27.125,33.125],[27.125,33.25],[27.0,33.25],[27.0,33.125],[27.125,33.125]],"center":[27.075,33.175],"bounds":[[27.0,33.125],[27.125,33.25]]},{"id":"Ed66","area":173,"ore":"gold","coords":[[26.375,33.25],[26.375,33.125],[26.5,33.125],[26.5,33.25],[26.375,33.25]],"center":[26.425,33.2],"bounds":[[26.375,33.125],[26.5,33.25]]},{"id":"Fc67","area":171,"ore":"gold","coords":[[27.375,33.25],[27.375,33.375],[27.25,33.375],[27.25,33.25],[27.375,33.25]],"center":[27.325,33.3],"bounds":[[27.25,33.25],[27.375,33.375]]},{"id":"Fb67","area":171,"ore":"gold","coords":[[27.125,33.375],[27.125,33.25],[27.25,33.25],[27.25,33.375],[27.125,33.375]],"center":[27.175,33.325],"bounds":[[27.125,33.25],[27.25,33.375]]},{"id":"Eg67","area":172,"ore":"gold","coords":[[26.875,33.25],[26.875,33.375],[26.75,33.375],[26.75,33.25],[26.875,33.25]],"center":[26.825,33.3],"bounds":[[26.75,33.25],[26.875,33.375]]},{"id":"Ee68","area":172,"ore":"gold","coords":[[26.625,33.375],[26.625,33.5],[26.5,33.5],[26.5,33.375],[26.625,33.375]],"center":[26.575,33.425],"bounds":[[26.5,33.375],[26.625,33.5]]},{"id":"Fb69","area":171,"ore":"gold","coords":[[27.125,33.625],[27.125,33.5],[27.25,33.5],[27.25,33.625],[27.125,33.625]],"center":[27.175,33.575],"bounds":[[27.125,33.5],[27.25,33.625]]},{"id":"Eg69","area":172,"ore":"gold","coords":[[26.875,33.5],[26.875,33.625],[26.75,33.625],[26.75,33.5],[26.875,33.5]],"center":[26.825,33.55],"bounds":[[26.75,33.5],[26.875,33.625]]},{"id":"Ee70","area":156,"ore":"gold","coords":[[26.62524,33.625006],[26.62524,33.750006],[26.50024,33.750006],[26.5,33.667069],[26.536294,33.667287],[26.536351,33.630561],[26.531044,33.625],[26.62524,33.625006]],"center":[26.559956,33.667493],"bounds":[[26.5,33.625],[26.62524,33.750006]]},{"id":"Ec70","area":163,"ore":"gold","coords":[[26.375,33.666928],[26.375,33.75],[26.25,33.75],[26.25,33.625],[26.340891,33.625],[26.340891,33.633553],[26.375,33.666928]],"center":[26.32954,33.673916],"bounds":[[26.25,33.625],[26.375,33.75]]},{"id":"De69","area":174,"ore":"gold","coords":[[25.625,33.5],[25.625,33.625],[25.5,33.625],[25.5,33.5],[25.625,33.5]],"center":[25.575,33.55],"bounds":[[25.5,33.5],[25.625,33.625]]},{"id":"Eg71","area":172,"ore":"gold","coords":[[26.875,33.75],[26.875,33.875],[26.75,33.875],[26.75,33.75],[26.875,33.75]],"center":[26.825,33.8],"bounds":[[26.75,33.75],[26.875,33.875]]},{"id":"Ch72","area":175,"ore":"gold","coords":[[24.875,34.0],[24.875,33.875],[25.0,33.875],[25.0,34.0],[24.875,34.0]],"center":[24.925,33.95],"bounds":[[24.875,33.875],[25.0,34.0]]},{"id":"Ce72","area":175,"ore":"gold","coords":[[24.625,33.875],[24.625,34.0],[24.5,34.0],[24.5,33.875],[24.625,33.875]],"center":[24.575,33.925],"bounds":[[24.5,33.875],[24.625,34.0]]},{"id":"Cd72","area":175,"ore":"gold","coords":[[24.375,34.0],[24.375,33.875],[24.5,33.875],[24.5,34.0],[24.375,34.0]],"center":[24.425,33.95],"bounds":[[24.375,33.875],[24.5,34.0]]},{"id":"Cb71","area":176,"ore":"gold","coords":[[24.125,33.875],[24.125,33.75],[24.25,33.75],[24.25,33.875],[24.125,33.875]],"center":[24.175,33.825],"bounds":[[24.125,33.75],[24.25,33.875]]},{"id":"Bg71","area":176,"ore":"gold","coords":[[23.875,33.75],[23.875,33.875],[23.75,33.875],[23.75,33.75],[23.875,33.75]],"center":[23.825,33.8],"bounds":[[23.75,33.75],[23.875,33.875]]},{"id":"Bf72","area":176,"ore":"gold","coords":[[23.625,34.0],[23.625,33.875],[23.75,33.875],[23.75,34.0],[23.625,34.0]],"center":[23.675,33.95],"bounds":[[23.625,33.875],[23.75,34.0]]},{"id":"Ea73","area":173,"ore":"gold","coords":[[26.075876,34.125],[26.0,34.125],[26.0,34.0],[26.125,34.0],[26.125009,34.025201],[26.075876,34.125]],"center":[26.06696,34.0667],"bounds":[[26.0,34.0],[26.125009,34.125]]},{"id":"Dg74","area":174,"ore":"gold","coords":[[25.875,34.125],[25.875,34.25],[25.75,34.25],[25.75,34.125],[25.875,34.125]],"center":[25.825,34.175],"bounds":[[25.75,34.125],[25.875,34.25]]},{"id":"Cb74","area":176,"ore":"gold","coords":[[24.125,34.25],[24.125,34.125],[24.25,34.125],[24.25,34.25],[24.125,34.25]],"center":[24.175,34.2],"bounds":[[24.125,34.125],[24.25,34.25]]},{"id":"De74","area":174,"ore":"gold","coords":[[25.625,34.125],[25.625,34.25],[25.5,34.25],[25.5,34.125],[25.625,34.125]],"center":[25.575,34.175],"bounds":[[25.5,34.125],[25.625,34.25]]},{"id":"Ch74","area":175,"ore":"gold","coords":[[24.875,34.25],[24.875,34.125],[25.0,34.125],[25.0,34.25],[24.875,34.25]],"center":[24.925,34.2],"bounds":[[24.875,34.125],[25.0,34.25]]},{"id":"Bg74","area":176,"ore":"gold","coords":[[23.875,34.125],[23.875,34.25],[23.75,34.25],[23.75,34.125],[23.875,34.125]],"center":[23.825,34.175],"bounds":[[23.75,34.125],[23.875,34.25]]},{"id":"Be74","area":177,"ore":"gold","coords":[[23.625,34.125],[23.625,34.25],[23.5,34.25],[23.5,34.125],[23.625,34.125]],"center":[23.575,34.175],"bounds":[[23.5,34.125],[23.625,34.25]]},{"id":"Dc75","area":174,"ore":"gold","coords":[[25.375,34.25],[25.375,34.375],[25.25,34.375],[25.25,34.25],[25.375,34.25]],"center":[25.325,34.3],"bounds":[[25.25,34.25],[25.375,34.375]]},{"id":"Cb76","area":176,"ore":"gold","coords":[[24.125,34.5],[24.125,34.375],[24.25,34.375],[24.25,34.5],[24.125,34.5]],"center":[24.175,34.45],"bounds":[[24.125,34.375],[24.25,34.5]]},{"id":"De76","area":174,"ore":"gold","coords":[[25.625,34.375],[25.625,34.5],[25.5,34.5],[25.5,34.375],[25.625,34.375]],"center":[25.575,34.425],"bounds":[[25.5,34.375],[25.625,34.5]]},{"id":"Db75","area":174,"ore":"gold","coords":[[25.125,34.375],[25.125,34.25],[25.25,34.25],[25.25,34.375],[25.125,34.375]],"center":[25.175,34.325],"bounds":[[25.125,34.25],[25.25,34.375]]},{"id":"Ch75","area":175,"ore":"gold","coords":[[24.875,34.375],[24.875,34.25],[25.0,34.25],[24.999948,34.374937],[24.875,34.375]],"center":[24.92499,34.324987],"bounds":[[24.875,34.25],[25.0,34.375]]},{"id":"Cc75","area":176,"ore":"gold","coords":[[24.375,34.25],[24.375,34.375],[24.25,34.375],[24.25,34.25],[24.375,34.25]],"center":[24.325,34.3],"bounds":[[24.25,34.25],[24.375,34.375]]},{"id":"Bh76","area":176,"ore":"gold","coords":[[23.875,34.5],[23.875,34.375],[24.0,34.375],[24.0,34.5],[23.875,34.5]],"center":[23.925,34.45],"bounds":[[23.875,34.375],[24.0,34.5]]},{"id":"Be76","area":177,"ore":"gold","coords":[[23.625,34.375],[23.625,34.5],[23.5,34.5],[23.5,34.375],[23.625,34.375]],"center":[23.575,34.425],"bounds":[[23.5,34.375],[23.625,34.5]]},{"id":"Bd75","area":177,"ore":"gold","coords":[[23.375,34.375],[23.375,34.25],[23.5,34.25],[23.5,34.375],[23.375,34.375]],"center":[23.425,34.325],"bounds":[[23.375,34.25],[23.5,34.375]]},{"id":"Ca78","area":176,"ore":"gold","coords":[[24.125,34.625],[24.125,34.75],[24.0,34.75],[24.0,34.625],[24.125,34.625]],"center":[24.075,34.675],"bounds":[[24.0,34.625],[24.125,34.75]]},{"id":"Ce78","area":175,"ore":"gold","coords":[[24.625,34.625],[24.625,34.75],[24.5,34.75],[24.5,34.625],[24.625,34.625]],"center":[24.575,34.675],"bounds":[[24.5,34.625],[24.625,34.75]]},{"id":"Cd78","area":175,"ore":"gold","coords":[[24.375,34.75],[24.375,34.625],[24.5,34.625],[24.5,34.75],[24.375,34.75]],"center":[24.425,34.7],"bounds":[[24.375,34.625],[24.5,34.75]]},{"id":"Bh78","area":176,"ore":"gold","coords":[[23.875,34.75],[23.875,34.625],[24.0,34.625],[24.0,34.75],[23.875,34.75]],"center":[23.925,34.7],"bounds":[[23.875,34.625],[24.0,34.75]]},{"id":"Be78","area":177,"ore":"gold","coords":[[23.625,34.625],[23.625,34.75],[23.5,34.75],[23.5,34.625],[23.625,34.625]],"center":[23.575,34.675],"bounds":[[23.5,34.625],[23.625,34.75]]},{"id":"Bd77","area":177,"ore":"gold","coords":[[23.375,34.625],[23.375,34.5],[23.5,34.5],[23.5,34.625],[23.375,34.625]],"center":[23.425,34.575],"bounds":[[23.375,34.5],[23.5,34.625]]},{"id":"Ba77","area":106,"ore":"gold","coords":[[23.05,34.625],[23.05,34.5],[23.125,34.5],[23.125,34.625],[23.05,34.625]],"center":[23.08,34.575],"bounds":[[23.05,34.5],[23.125,34.625]]},{"id":"Ca80","area":176,"ore":"gold","coords":[[24.125,34.875],[24.125,35.0],[24.0,35.0],[24.0,34.875],[24.125,34.875]],"center":[24.075,34.925],"bounds":[[24.0,34.875],[24.125,35.0]]},{"id":"Cf80","area":175,"ore":"gold","coords":[[24.625,35.0],[24.625,34.875],[24.75,34.875],[24.75,35.0],[24.625,35.0]],"center":[24.675,34.95],"bounds":[[24.625,34.875],[24.75,35.0]]},{"id":"Cc80","area":176,"ore":"gold","coords":[[24.375,34.875],[24.375,35.0],[24.25,35.0],[24.25,34.875],[24.375,34.875]],"center":[24.325,34.925],"bounds":[[24.25,34.875],[24.375,35.0]]},{"id":"Bh80","area":176,"ore":"gold","coords":[[23.875,35.0],[23.875,34.875],[24.0,34.875],[24.0,35.0],[23.875,35.0]],"center":[23.925,34.95],"bounds":[[23.875,34.875],[24.0,35.0]]},{"id":"Be80","area":177,"ore":"gold","coords":[[23.625,34.875],[23.625,35.0],[23.5,35.0],[23.5,34.875],[23.625,34.875]],"center":[23.575,34.925],"bounds":[[23.5,34.875],[23.625,35.0]]},{"id":"Bc79","area":177,"ore":"gold","coords":[[23.375,34.75],[23.375,34.875],[23.25,34.875],[23.25,34.75],[23.375,34.75]],"center":[23.325,34.8],"bounds":[[23.25,34.75],[23.375,34.875]]},{"id":"Ba79","area":106,"ore":"gold","coords":[[23.05,34.875],[23.05,34.75],[23.125,34.75],[23.125,34.875],[23.05,34.875]],"center":[23.08,34.825],"bounds":[[23.05,34.75],[23.125,34.875]]},{"id":"Bh82","area":176,"ore":"gold","coords":[[23.875,35.25],[23.875,35.125],[24.0,35.125],[24.0,35.25],[23.875,35.25]],"center":[23.925,35.2],"bounds":[[23.875,35.125],[24.0,35.25]]},{"id":"Ba81","area":106,"ore":"gold","coords":[[23.05,35.125],[23.05,35.0],[23.125,35.0],[23.125,35.125],[23.05,35.125]],"center":[23.08,35.075],"bounds":[[23.05,35.0],[23.125,35.125]]},{"id":"Bb83","area":177,"ore":"gold","coords":[[23.125,35.375],[23.125,35.25],[23.25,35.25],[23.25,35.375],[23.125,35.375]],"center":[23.175,35.325],"bounds":[[23.125,35.25],[23.25,35.375]]},{"id":"Ba80","area":106,"ore":"gold","coords":[[23.05,35.0],[23.05,34.875],[23.125,34.875],[23.125,35.0],[23.05,35.0]],"center":[23.08,34.95],"bounds":[[23.05,34.875],[23.125,35.0]]},{"id":"Ba78","area":106,"ore":"gold","coords":[[23.05,34.75],[23.05,34.625],[23.125,34.625],[23.125,34.75],[23.05,34.75]],"center":[23.08,34.7],"bounds":[[23.05,34.625],[23.125,34.75]]},{"id":"Ba76","area":106,"ore":"gold","coords":[[23.05,34.5],[23.05,34.375],[23.125,34.375],[23.125,34.5],[23.05,34.5]],"center":[23.08,34.45],"bounds":[[23.05,34.375],[23.125,34.5]]},{"id":"Bb77","area":177,"ore":"gold","coords":[[23.125,34.625],[23.125,34.5],[23.25,34.5],[23.25,34.625],[23.125,34.625]],"center":[23.175,34.575],"bounds":[[23.125,34.5],[23.25,34.625]]},{"id":"Bb79","area":177,"ore":"gold","coords":[[23.125,34.875],[23.125,34.75],[23.25,34.75],[23.25,34.875],[23.125,34.875]],"center":[23.175,34.825],"bounds":[[23.125,34.75],[23.25,34.875]]},{"id":"Bb81","area":177,"ore":"gold","coords":[[23.125,35.125],[23.125,35.0],[23.25,35.0],[23.25,35.125],[23.125,35.125]],"center":[23.175,35.075],"bounds":[[23.125,35.0],[23.25,35.125]]},{"id":"Ba83","area":106,"ore":"gold","coords":[[23.05,35.375],[23.05,35.25],[23.125,35.25],[23.125,35.375],[23.05,35.375]],"center":[23.08,35.325],"bounds":[[23.05,35.25],[23.125,35.375]]},{"id":"Bc83","area":177,"ore":"gold","coords":[[23.375,35.25],[23.375,35.375],[23.25,35.375],[23.25,35.25],[23.375,35.25]],"center":[23.325,35.3],"bounds":[[23.25,35.25],[23.375,35.375]]},{"id":"Bd80","area":177,"ore":"gold","coords":[[23.375,35.0],[23.375,34.875],[23.5,34.875],[23.5,35.0],[23.375,35.0]],"center":[23.425,34.95],"bounds":[[23.375,34.875],[23.5,35.0]]},{"id":"Bc78","area":177,"ore":"gold","coords":[[23.375,34.625],[23.375,34.75],[23.25,34.75],[23.25,34.625],[23.375,34.625]],"center":[23.325,34.675],"bounds":[[23.25,34.625],[23.375,34.75]]},{"id":"Bd76","area":177,"ore":"gold","coords":[[23.375,34.5],[23.375,34.375],[23.5,34.375],[23.5,34.5],[23.375,34.5]],"center":[23.425,34.45],"bounds":[[23.375,34.375],[23.5,34.5]]},{"id":"Bd73","area":177,"ore":"gold","coords":[[23.375,34.125],[23.375,34.0],[23.5,34.0],[23.5,34.125],[23.375,34.125]],"center":[23.425,34.075],"bounds":[[23.375,34.0],[23.5,34.125]]},{"id":"Bd72","area":177,"ore":"gold","coords":[[23.375,34.0],[23.375,33.875],[23.5,33.875],[23.5,34.0],[23.375,34.0]],"center":[23.425,33.95],"bounds":[[23.375,33.875],[23.5,34.0]]},{"id":"Bd74","area":177,"ore":"gold","coords":[[23.375,34.25],[23.375,34.125],[23.5,34.125],[23.5,34.25],[23.375,34.25]],"center":[23.425,34.2],"bounds":[[23.375,34.125],[23.5,34.25]]},{"id":"Bc77","area":177,"ore":"gold","coords":[[23.375,34.5],[23.375,34.625],[23.25,34.625],[23.25,34.5],[23.375,34.5]],"center":[23.325,34.55],"bounds":[[23.25,34.5],[23.375,34.625]]},{"id":"Bd79","area":177,"ore":"gold","coords":[[23.375,34.875],[23.375,34.75],[23.5,34.75],[23.5,34.875],[23.375,34.875]],"center":[23.425,34.825],"bounds":[[23.375,34.75],[23.5,34.875]]},{"id":"Bf83","area":177,"ore":"gold","coords":[[23.625,35.375],[23.625,35.25],[23.75,35.25],[23.75,35.375],[23.625,35.375]],"center":[23.675,35.325],"bounds":[[23.625,35.25],[23.75,35.375]]},{"id":"Be77","area":177,"ore":"gold","coords":[[23.625,34.5],[23.625,34.625],[23.5,34.625],[23.5,34.5],[23.625,34.5]],"center":[23.575,34.55],"bounds":[[23.5,34.5],[23.625,34.625]]},{"id":"Bf75","area":176,"ore":"gold","coords":[[23.625,34.375],[23.625,34.25],[23.75,34.25],[23.75,34.375],[23.625,34.375]],"center":[23.675,34.325],"bounds":[[23.625,34.25],[23.75,34.375]]},{"id":"Bf73","area":176,"ore":"gold","coords":[[23.625,34.125],[23.625,34.0],[23.75,34.0],[23.75,34.125],[23.625,34.125]],"center":[23.675,34.075],"bounds":[[23.625,34.0],[23.75,34.125]]},{"id":"Be71","area":177,"ore":"gold","coords":[[23.625,33.75],[23.625,33.875],[23.5,33.875],[23.5,33.75],[23.625,33.75]],"center":[23.575,33.8],"bounds":[[23.5,33.75],[23.625,33.875]]},{"id":"Be72","area":177,"ore":"gold","coords":[[23.625,33.875],[23.625,34.0],[23.5,34.0],[23.5,33.875],[23.625,33.875]],"center":[23.575,33.925],"bounds":[[23.5,33.875],[23.625,34.0]]},{"id":"Bf74","area":176,"ore":"gold","coords":[[23.625,34.25],[23.625,34.125],[23.75,34.125],[23.75,34.25],[23.625,34.25]],"center":[23.675,34.2],"bounds":[[23.625,34.125],[23.75,34.25]]},{"id":"Bf76","area":176,"ore":"gold","coords":[[23.625,34.5],[23.625,34.375],[23.75,34.375],[23.75,34.5],[23.625,34.5]],"center":[23.675,34.45],"bounds":[[23.625,34.375],[23.75,34.5]]},{"id":"Bf78","area":176,"ore":"gold","coords":[[23.625,34.75],[23.625,34.625],[23.75,34.625],[23.75,34.75],[23.625,34.75]],"center":[23.675,34.7],"bounds":[[23.625,34.625],[23.75,34.75]]},{"id":"Bf80","area":177,"ore":"gold","coords":[[23.625,35.0],[23.625,34.875],[23.75,34.875],[23.75,35.0],[23.625,35.0]],"center":[23.675,34.95],"bounds":[[23.625,34.875],[23.75,35.0]]},{"id":"Bh83","area":176,"ore":"gold","coords":[[23.875,35.375],[23.875,35.25],[24.0,35.25],[24.0,35.375],[23.875,35.375]],"center":[23.925,35.325],"bounds":[[23.875,35.25],[24.0,35.375]]},{"id":"Bh81","area":176,"ore":"gold","coords":[[23.875,35.125],[23.875,35.0],[24.0,35.0],[24.0,35.125],[23.875,35.125]],"center":[23.925,35.075],"bounds":[[23.875,35.0],[24.0,35.125]]},{"id":"Bh79","area":176,"ore":"gold","coords":[[23.875,34.875],[23.875,34.75],[24.0,34.75],[24.0,34.875],[23.875,34.875]],"center":[23.925,34.825],"bounds":[[23.875,34.75],[24.0,34.875]]},{"id":"Bg77","area":176,"ore":"gold","coords":[[23.875,34.5],[23.875,34.625],[23.75,34.625],[23.75,34.5],[23.875,34.5]],"center":[23.825,34.55],"bounds":[[23.75,34.5],[23.875,34.625]]},{"id":"Bg75","area":176,"ore":"gold","coords":[[23.875,34.25],[23.875,34.375],[23.75,34.375],[23.75,34.25],[23.875,34.25]],"center":[23.825,34.3],"bounds":[[23.75,34.25],[23.875,34.375]]},{"id":"Bh73","area":176,"ore":"gold","coords":[[23.875,34.125],[23.875,34.0],[24.0,34.0],[24.0,34.125],[23.875,34.125]],"center":[23.925,34.075],"bounds":[[23.875,34.0],[24.0,34.125]]},{"id":"Bg72","area":176,"ore":"gold","coords":[[23.875,33.875],[23.875,34.0],[23.75,34.0],[23.75,33.875],[23.875,33.875]],"center":[23.825,33.925],"bounds":[[23.75,33.875],[23.875,34.0]]},{"id":"Bh71","area":176,"ore":"gold","coords":[[23.875,33.875],[23.875,33.75],[24.0,33.75],[24.0,33.875],[23.875,33.875]],"center":[23.925,33.825],"bounds":[[23.875,33.75],[24.0,33.875]]},{"id":"Bh74","area":176,"ore":"gold","coords":[[23.875,34.25],[23.875,34.125],[24.0,34.125],[24.0,34.25],[23.875,34.25]],"center":[23.925,34.2],"bounds":[[23.875,34.125],[24.0,34.25]]},{"id":"Bg76","area":176,"ore":"gold","coords":[[23.875,34.375],[23.875,34.5],[23.75,34.5],[23.75,34.375],[23.875,34.375]],"center":[23.825,34.425],"bounds":[[23.75,34.375],[23.875,34.5]]},{"id":"Bg78","area":176,"ore":"gold","coords":[[23.875,34.625],[23.875,34.75],[23.75,34.75],[23.75,34.625],[23.875,34.625]],"center":[23.825,34.675],"bounds":[[23.75,34.625],[23.875,34.75]]},{"id":"Bg80","area":176,"ore":"gold","coords":[[23.875,34.875],[23.875,35.0],[23.75,35.0],[23.75,34.875],[23.875,34.875]],"center":[23.825,34.925],"bounds":[[23.75,34.875],[23.875,35.0]]},{"id":"Bg82","area":176,"ore":"gold","coords":[[23.875,35.125],[23.875,35.25],[23.75,35.25],[23.75,35.125],[23.875,35.125]],"center":[23.825,35.175],"bounds":[[23.75,35.125],[23.875,35.25]]},{"id":"Ca79","area":176,"ore":"gold","coords":[[24.125,34.75],[24.125,34.875],[24.0,34.875],[24.0,34.75],[24.125,34.75]],"center":[24.075,34.8],"bounds":[[24.0,34.75],[24.125,34.875]]},{"id":"Cb77","area":176,"ore":"gold","coords":[[24.125,34.625],[24.125,34.5],[24.25,34.5],[24.25,34.625],[24.125,34.625]],"center":[24.175,34.575],"bounds":[[24.125,34.5],[24.25,34.625]]},{"id":"Cb75","area":176,"ore":"gold","coords":[[24.125,34.375],[24.125,34.25],[24.25,34.25],[24.25,34.375],[24.125,34.375]],"center":[24.175,34.325],"bounds":[[24.125,34.25],[24.25,34.375]]},{"id":"Ca73","area":176,"ore":"gold","coords":[[24.125,34.0],[24.125,34.125],[24.0,34.125],[24.0,34.0],[24.125,34.0]],"center":[24.075,34.05],"bounds":[[24.0,34.0],[24.125,34.125]]},{"id":"Cb72","area":176,"ore":"gold","coords":[[24.125,34.0],[24.125,33.875],[24.25,33.875],[24.25,34.0],[24.125,34.0]],"center":[24.175,33.95],"bounds":[[24.125,33.875],[24.25,34.0]]},{"id":"Ca71","area":176,"ore":"gold","coords":[[24.125,33.75],[24.125,33.875],[24.0,33.875],[24.0,33.75],[24.125,33.75]],"center":[24.075,33.8],"bounds":[[24.0,33.75],[24.125,33.875]]},{"id":"Ca74","area":176,"ore":"gold","coords":[[24.125,34.125],[24.125,34.25],[24.0,34.25],[24.0,34.125],[24.125,34.125]],"center":[24.075,34.175],"bounds":[[24.0,34.125],[24.125,34.25]]},{"id":"Ca76","area":176,"ore":"gold","coords":[[24.125,34.375],[24.125,34.5],[24.0,34.5],[24.0,34.375],[24.125,34.375]],"center":[24.075,34.425],"bounds":[[24.0,34.375],[24.125,34.5]]},{"id":"Cb80","area":176,"ore":"gold","coords":[[24.125,35.0],[24.125,34.875],[24.25,34.875],[24.25,35.0],[24.125,35.0]],"center":[24.175,34.95],"bounds":[[24.125,34.875],[24.25,35.0]]},{"id":"Cd79","area":176,"ore":"gold","coords":[[24.375,34.875],[24.375,34.75],[24.5,34.75],[24.5,34.875],[24.375,34.875]],"center":[24.425,34.825],"bounds":[[24.375,34.75],[24.5,34.875]]},{"id":"Cc77","area":176,"ore":"gold","coords":[[24.375,34.5],[24.375,34.625],[24.25,34.625],[24.25,34.5],[24.375,34.5]],"center":[24.325,34.55],"bounds":[[24.25,34.5],[24.375,34.625]]},{"id":"Cd76","area":175,"ore":"gold","coords":[[24.375,34.5],[24.375,34.375],[24.5,34.375],[24.5,34.5],[24.375,34.5]],"center":[24.425,34.45],"bounds":[[24.375,34.375],[24.5,34.5]]},{"id":"Cd73","area":175,"ore":"gold","coords":[[24.375,34.125],[24.375,34.0],[24.5,34.0],[24.5,34.125],[24.375,34.125]],"center":[24.425,34.075],"bounds":[[24.375,34.0],[24.5,34.125]]},{"id":"Cd71","area":175,"ore":"gold","coords":[[24.375,33.875],[24.375,33.75],[24.5,33.75],[24.5,33.875],[24.375,33.875]],"center":[24.425,33.825],"bounds":[[24.375,33.75],[24.5,33.875]]},{"id":"Cc72","area":176,"ore":"gold","coords":[[24.375,33.875],[24.375,34.0],[24.25,34.0],[24.25,33.875],[24.375,33.875]],"center":[24.325,33.925],"bounds":[[24.25,33.875],[24.375,34.0]]},{"id":"Cc74","area":176,"ore":"gold","coords":[[24.375,34.125],[24.375,34.25],[24.25,34.25],[24.25,34.125],[24.375,34.125]],"center":[24.325,34.175],"bounds":[[24.25,34.125],[24.375,34.25]]},{"id":"Cd75","area":175,"ore":"gold","coords":[[24.375,34.375],[24.375,34.25],[24.5,34.25],[24.5,34.375],[24.375,34.375]],"center":[24.425,34.325],"bounds":[[24.375,34.25],[24.5,34.375]]},{"id":"Cd80","area":176,"ore":"gold","coords":[[24.375,35.0],[24.375,34.875],[24.5,34.875],[24.5,35.0],[24.375,35.0]],"center":[24.425,34.95],"bounds":[[24.375,34.875],[24.5,35.0]]},{"id":"Cf77","area":175,"ore":"gold","coords":[[24.625,34.625],[24.625,34.5],[24.75,34.5],[24.75,34.625],[24.625,34.625]],"center":[24.675,34.575],"bounds":[[24.625,34.5],[24.75,34.625]]},{"id":"Ce76","area":175,"ore":"gold","coords":[[24.625,34.375],[24.625,34.5],[24.5,34.5],[24.5,34.375],[24.625,34.375]],"center":[24.575,34.425],"bounds":[[24.5,34.375],[24.625,34.5]]},{"id":"Ce73","area":175,"ore":"gold","coords":[[24.625,34.0],[24.625,34.125],[24.5,34.125],[24.5,34.0],[24.625,34.0]],"center":[24.575,34.05],"bounds":[[24.5,34.0],[24.625,34.125]]},{"id":"Cf71","area":175,"ore":"gold","coords":[[24.625,33.875],[24.625,33.75],[24.75,33.75],[24.75,33.875],[24.625,33.875]],"center":[24.675,33.825],"bounds":[[24.625,33.75],[24.75,33.875]]},{"id":"Cf70","area":175,"ore":"gold","coords":[[24.625,33.75],[24.625,33.625],[24.75,33.625],[24.75,33.75],[24.625,33.75]],"center":[24.675,33.7],"bounds":[[24.625,33.625],[24.75,33.75]]},{"id":"Ce75","area":175,"ore":"gold","coords":[[24.625,34.25],[24.625,34.375],[24.5,34.375],[24.5,34.25],[24.625,34.25]],"center":[24.575,34.3],"bounds":[[24.5,34.25],[24.625,34.375]]},{"id":"Ch73","area":175,"ore":"gold","coords":[[24.875,34.125],[24.875,34.0],[25.0,34.0],[25.0,34.125],[24.875,34.125]],"center":[24.925,34.075],"bounds":[[24.875,34.0],[25.0,34.125]]},{"id":"Ch71","area":175,"ore":"gold","coords":[[24.875,33.875],[24.875,33.75],[25.0,33.75],[25.0,33.875],[24.875,33.875]],"center":[24.925,33.825],"bounds":[[24.875,33.75],[25.0,33.875]]},{"id":"Cg70","area":175,"ore":"gold","coords":[[24.875,33.625],[24.875,33.75],[24.75,33.75],[24.75,33.625],[24.875,33.625]],"center":[24.825,33.675],"bounds":[[24.75,33.625],[24.875,33.75]]},{"id":"Ec69","area":140,"ore":"gold","coords":[[26.340869,33.615731],[26.340869,33.625008],[26.250359,33.625008],[26.250359,33.500008],[26.324491,33.5],[26.324491,33.550905],[26.375373,33.550905],[26.375,33.615731],[26.340869,33.615731]],"center":[26.324742,33.57767],"bounds":[[26.250359,33.5],[26.375373,33.625008]]},{"id":"Ed72","area":173,"ore":"gold","coords":[[26.375001,33.998902],[26.375,33.875],[26.5,33.875],[26.500008,33.896422],[26.375001,33.998902]],"center":[26.425002,33.928845],"bounds":[[26.375,33.875],[26.500008,33.998902]]},{"id":"Ee69","area":171,"ore":"gold","coords":[[26.625,33.5],[26.625,33.625],[26.531044,33.625],[26.525154,33.619198],[26.5,33.619198],[26.5,33.5],[26.625,33.5]],"center":[26.5616,33.569771],"bounds":[[26.5,33.5],[26.625,33.625]]},{"id":"Ef68","area":172,"ore":"gold","coords":[[26.625,33.5],[26.625,33.375],[26.75,33.375],[26.75,33.5],[26.625,33.5]],"center":[26.675,33.45],"bounds":[[26.625,33.375],[26.75,33.5]]},{"id":"Ef70","area":172,"ore":"gold","coords":[[26.625,33.75],[26.625,33.625],[26.75,33.625],[26.75,33.75],[26.625,33.75]],"center":[26.675,33.7],"bounds":[[26.625,33.625],[26.75,33.75]]},{"id":"Ef71","area":172,"ore":"gold","coords":[[26.625,33.875],[26.625,33.75],[26.75,33.75],[26.75,33.875],[26.625,33.875]],"center":[26.675,33.825],"bounds":[[26.625,33.75],[26.75,33.875]]},{"id":"Eh70","area":172,"ore":"gold","coords":[[26.875,33.75],[26.875,33.625],[27.0,33.625],[27.0,33.75],[26.875,33.75]],"center":[26.925,33.7],"bounds":[[26.875,33.625],[27.0,33.75]]},{"id":"Eg68","area":172,"ore":"gold","coords":[[26.875,33.375],[26.875,33.5],[26.75,33.5],[26.75,33.375],[26.875,33.375]],"center":[26.825,33.425],"bounds":[[26.75,33.375],[26.875,33.5]]},{"id":"Eh65","area":172,"ore":"gold","coords":[[26.875,33.125],[26.875,33.0],[27.0,33.0],[27.0,33.125],[26.875,33.125]],"center":[26.925,33.075],"bounds":[[26.875,33.0],[27.0,33.125]]},{"id":"Eh66","area":172,"ore":"gold","coords":[[26.875,33.25],[26.875,33.125],[27.0,33.125],[27.0,33.25],[26.875,33.25]],"center":[26.925,33.2],"bounds":[[26.875,33.125],[27.0,33.25]]},{"id":"Eh67","area":172,"ore":"gold","coords":[[26.875,33.375],[26.875,33.25],[27.0,33.25],[27.0,33.375],[26.875,33.375]],"center":[26.925,33.325],"bounds":[[26.875,33.25],[27.0,33.375]]},{"id":"Eh69","area":172,"ore":"gold","coords":[[26.875,33.625],[26.875,33.5],[27.0,33.5],[27.0,33.625],[26.875,33.625]],"center":[26.925,33.575],"bounds":[[26.875,33.5],[27.0,33.625]]},{"id":"Fa68","area":172,"ore":"gold","coords":[[27.125,33.375],[27.125,33.5],[27.0,33.5],[27.0,33.375],[27.125,33.375]],"center":[27.075,33.425],"bounds":[[27.0,33.375],[27.125,33.5]]},{"id":"Fb65","area":171,"ore":"gold","coords":[[27.125,33.125],[27.125,33.0],[27.25,33.0],[27.25,33.125],[27.125,33.125]],"center":[27.175,33.075],"bounds":[[27.125,33.0],[27.25,33.125]]},{"id":"Fb66","area":171,"ore":"gold","coords":[[27.125,33.25],[27.125,33.125],[27.25,33.125],[27.25,33.25],[27.125,33.25]],"center":[27.175,33.2],"bounds":[[27.125,33.125],[27.25,33.25]]},{"id":"Fa67","area":172,"ore":"gold","coords":[[27.125,33.25],[27.125,33.375],[27.0,33.375],[27.0,33.25],[27.125,33.25]],"center":[27.075,33.3],"bounds":[[27.0,33.25],[27.125,33.375]]},{"id":"Fa69","area":172,"ore":"gold","coords":[[27.125,33.5],[27.125,33.625],[27.0,33.625],[27.0,33.5],[27.125,33.5]],"center":[27.075,33.55],"bounds":[[27.0,33.5],[27.125,33.625]]},{"id":"Fd68","area":171,"ore":"gold","coords":[[27.375,33.5],[27.375,33.375],[27.5,33.375],[27.5,33.5],[27.375,33.5]],"center":[27.425,33.45],"bounds":[[27.375,33.375],[27.5,33.5]]},{"id":"Fd65","area":171,"ore":"gold","coords":[[27.375,33.125],[27.375,33.0],[27.5,33.0],[27.5,33.125],[27.375,33.125]],"center":[27.425,33.075],"bounds":[[27.375,33.0],[27.5,33.125]]},{"id":"Fc63","area":171,"ore":"gold","coords":[[27.375,32.75],[27.375,32.875],[27.25,32.875],[27.25,32.75],[27.375,32.75]],"center":[27.325,32.8],"bounds":[[27.25,32.75],[27.375,32.875]]},{"id":"Fd64","area":171,"ore":"gold","coords":[[27.375,33.0],[27.375,32.875],[27.5,32.875],[27.5,33.0],[27.375,33.0]],"center":[27.425,32.95],"bounds":[[27.375,32.875],[27.5,33.0]]},{"id":"Fc66","area":171,"ore":"gold","coords":[[27.375,33.125],[27.375,33.25],[27.25,33.25],[27.25,33.125],[27.375,33.125]],"center":[27.325,33.175],"bounds":[[27.25,33.125],[27.375,33.25]]},{"id":"Fd67","area":171,"ore":"gold","coords":[[27.375,33.375],[27.375,33.25],[27.5,33.25],[27.5,33.375],[27.375,33.375]],"center":[27.425,33.325],"bounds":[[27.375,33.25],[27.5,33.375]]},{"id":"Fe67","area":171,"ore":"gold","coords":[[27.625,33.25],[27.625,33.375],[27.5,33.375],[27.5,33.25],[27.625,33.25]],"center":[27.575,33.3],"bounds":[[27.5,33.25],[27.625,33.375]]},{"id":"Ff66","area":171,"ore":"gold","coords":[[27.625,33.25],[27.625,33.125],[27.75,33.125],[27.75,33.25],[27.625,33.25]],"center":[27.675,33.2],"bounds":[[27.625,33.125],[27.75,33.25]]},{"id":"Fe64","area":171,"ore":"gold","coords":[[27.625,32.875],[27.625,33.0],[27.5,33.0],[27.5,32.875],[27.625,32.875]],"center":[27.575,32.925],"bounds":[[27.5,32.875],[27.625,33.0]]},{"id":"Fe62","area":171,"ore":"gold","coords":[[27.625,32.625],[27.625,32.75],[27.5,32.75],[27.5,32.625],[27.625,32.625]],"center":[27.575,32.675],"bounds":[[27.5,32.625],[27.625,32.75]]},{"id":"Ff63","area":103,"ore":"gold","coords":[[27.625,32.875],[27.625,32.75],[27.700043,32.75],[27.700135,32.875],[27.625,32.875]],"center":[27.655036,32.825],"bounds":[[27.625,32.75],[27.700135,32.875]]},{"id":"Ff65","area":107,"ore":"gold","coords":[[27.625,33.125],[27.625,33.0],[27.700117,33.0],[27.7,33.116667],[27.750004,33.116667],[27.75,33.125],[27.625,33.125]],"center":[27.68216,33.086905],"bounds":[[27.625,33.0],[27.750004,33.125]]},{"id":"Fh64","area":136,"ore":"gold","coords":[[27.900116,33.0],[27.900135,32.875],[28.0,32.875],[28.0,33.0],[27.900116,33.0]],"center":[27.940073,32.95],"bounds":[[27.900116,32.875],[28.0,33.0]]},{"id":"Fh62","area":161,"ore":"gold","coords":[[27.875011,32.716667],[27.875,32.625],[28.0,32.625],[28.0,32.75],[27.900043,32.75],[27.9,32.716667],[27.875011,32.716667]],"center":[27.917866,32.7],"bounds":[[27.875,32.625],[28.0,32.75]]},{"id":"Fg66","area":170,"ore":"gold","coords":[[27.875,33.125],[27.875,33.25],[27.75,33.25],[27.75,33.125],[27.875,33.125]],"center":[27.825,33.175],"bounds":[[27.75,33.125],[27.875,33.25]]},{"id":"Df75","area":174,"ore":"gold","coords":[[25.625,34.375],[25.625,34.25],[25.75,34.25],[25.75,34.375],[25.625,34.375]],"center":[25.675,34.325],"bounds":[[25.625,34.25],[25.75,34.375]]},{"id":"Df69","area":174,"ore":"gold","coords":[[25.625,33.625],[25.625,33.5],[25.75,33.5],[25.75,33.625],[25.625,33.625]],"center":[25.675,33.575],"bounds":[[25.625,33.5],[25.75,33.625]]},{"id":"Df74","area":174,"ore":"gold","coords":[[25.625,34.25],[25.625,34.125],[25.75,34.125],[25.75,34.25],[25.625,34.25]],"center":[25.675,34.2],"bounds":[[25.625,34.125],[25.75,34.25]]},{"id":"Df76","area":174,"ore":"gold","coords":[[25.625,34.5],[25.625,34.375],[25.75,34.375],[25.75,34.5],[25.625,34.5]],"center":[25.675,34.45],"bounds":[[25.625,34.375],[25.75,34.5]]},{"id":"Dd69","area":174,"ore":"gold","coords":[[25.375,33.625],[25.375,33.5],[25.5,33.5],[25.5,33.625],[25.375,33.625]],"center":[25.425,33.575],"bounds":[[25.375,33.5],[25.5,33.625]]},{"id":"Dd75","area":174,"ore":"gold","coords":[[25.375,34.375],[25.375,34.25],[25.5,34.25],[25.5,34.375],[25.375,34.375]],"center":[25.425,34.325],"bounds":[[25.375,34.25],[25.5,34.375]]},{"id":"Db78","area":174,"ore":"gold","coords":[[25.125,34.75],[25.125,34.625],[25.25,34.625],[25.25,34.75],[25.125,34.75]],"center":[25.175,34.7],"bounds":[[25.125,34.625],[25.25,34.75]]},{"id":"Db77","area":174,"ore":"gold","coords":[[25.125,34.625],[25.125,34.5],[25.25,34.5],[25.25,34.625],[25.125,34.625]],"center":[25.175,34.575],"bounds":[[25.125,34.5],[25.25,34.625]]},{"id":"Dh68","area":173,"ore":"gold","coords":[[25.875,33.5],[25.875,33.375],[26.0,33.375],[26.0,33.5],[25.875,33.5]],"center":[25.925,33.45],"bounds":[[25.875,33.375],[26.0,33.5]]},{"id":"Dh74","area":173,"ore":"gold","coords":[[26.000009,34.151552],[25.948618,34.154205],[25.949884,34.207158],[25.999222,34.173066],[25.999191,34.25015],[25.875,34.25],[25.875,34.125],[26.0,34.125],[26.000009,34.151552]],"center":[25.96077,34.176409],"bounds":[[25.875,34.125],[26.000009,34.25015]]},{"id":"Ea71","area":173,"ore":"gold","coords":[[26.125,33.75],[26.125,33.875],[26.0,33.875],[26.0,33.75],[26.125,33.75]],"center":[26.075,33.8],"bounds":[[26.0,33.75],[26.125,33.875]]},{"id":"Dg69","area":170,"ore":"gold","coords":[[25.75,33.625],[25.75,33.5],[25.812558,33.499997],[25.812081,33.508325],[25.841339,33.510761],[25.841608,33.5],[25.875,33.5],[25.875,33.625],[25.75,33.625]],"center":[25.811954,33.543787],"bounds":[[25.75,33.499997],[25.875,33.625]]},{"id":"Dc71","area":87,"ore":"gold","coords":[[25.375,33.875],[25.25,33.75],[25.375,33.75],[25.375,33.875]],"center":[25.34375,33.8125],"bounds":[[25.25,33.75],[25.375,33.875]]},{"id":"Ec68","area":151,"ore":"gold","coords":[[26.375,33.379476],[26.375,33.431711],[26.355052,33.445503],[26.355052,33.470512],[26.344065,33.470512],[26.344065,33.488015],[26.324491,33.488015],[26.324491,33.5],[26.25,33.5],[26.25,33.375],[26.332567,33.375],[26.332567,33.379476],[26.375,33.379476]],"center":[26.333642,33.43713],"bounds":[[26.25,33.375],[26.375,33.5]]},{"id":"Ed70","area":114,"ore":"gold","coords":[[26.375,33.667424],[26.5,33.667069],[26.5,33.75],[26.375,33.75],[26.375,33.667424]],"center":[26.425,33.700383],"bounds":[[26.375,33.667069],[26.5,33.75]]},{"id":"Cd74","area":175,"ore":"gold","coords":[[24.5,34.125],[24.5,34.25],[24.375,34.25],[24.375,34.125],[24.5,34.125]],"center":[24.45,34.175],"bounds":[[24.375,34.125],[24.5,34.25]]},{"id":"Dc76","area":174,"ore":"gold","coords":[[25.375,34.375],[25.375,34.5],[25.25,34.5],[25.25,34.375],[25.375,34.375]],"center":[25.325,34.425],"bounds":[[25.25,34.375],[25.375,34.5]]},{"id":"Dd76","area":174,"ore":"gold","coords":[[25.375,34.5],[25.375,34.375],[25.5,34.375],[25.5,34.5],[25.375,34.5]],"center":[25.425,34.45],"bounds":[[25.375,34.375],[25.5,34.5]]},{"id":"Dc77","area":174,"ore":"gold","coords":[[25.306275,34.625],[25.25,34.625],[25.25,34.5],[25.375,34.5],[25.37501,34.529489],[25.342087,34.529155],[25.341967,34.59177],[25.306647,34.591276],[25.306275,34.625]],"center":[25.317029,34.568521],"bounds":[[25.25,34.5],[25.37501,34.625]]},{"id":"Ee71","area":165,"ore":"gold","coords":[[26.500133,33.83908],[26.546503,33.839759],[26.546558,33.809802],[26.500236,33.809199],[26.500422,33.750083],[26.547383,33.75],[26.547,33.768333],[26.5841,33.768333],[26.5841,33.75],[26.625,33.75],[26.625,33.875],[26.5,33.875],[26.500133,33.83908]],"center":[26.546659,33.801821],"bounds":[[26.5,33.75],[26.625,33.875]]},{"id":"Cc78","area":176,"ore":"gold","coords":[[24.375,34.625],[24.375,34.75],[24.25,34.75],[24.25,34.625],[24.375,34.625]],"center":[24.325,34.675],"bounds":[[24.25,34.625],[24.375,34.75]]},{"id":"Cc79","area":176,"ore":"gold","coords":[[24.375,34.75],[24.375,34.875],[24.25,34.875],[24.25,34.75],[24.375,34.75]],"center":[24.325,34.8],"bounds":[[24.25,34.75],[24.375,34.875]]},{"id":"Cb79","area":176,"ore":"gold","coords":[[24.125,34.875],[24.125,34.75],[24.25,34.75],[24.25,34.875],[24.125,34.875]],"center":[24.175,34.825],"bounds":[[24.125,34.75],[24.25,34.875]]},{"id":"Cb78","area":176,"ore":"gold","coords":[[24.125,34.75],[24.125,34.625],[24.25,34.625],[24.25,34.75],[24.125,34.75]],"center":[24.175,34.7],"bounds":[[24.125,34.625],[24.25,34.75]]},{"id":"Be82","area":177,"ore":"gold","coords":[[23.625,35.125],[23.625,35.25],[23.5,35.25],[23.5,35.125],[23.625,35.125]],"center":[23.575,35.175],"bounds":[[23.5,35.125],[23.625,35.25]]},{"id":"Bd81","area":177,"ore":"gold","coords":[[23.375,35.125],[23.375,35.0],[23.5,35.0],[23.5,35.125],[23.375,35.125]],"center":[23.425,35.075],"bounds":[[23.375,35.0],[23.5,35.125]]},{"id":"Bd82","area":177,"ore":"gold","coords":[[23.375,35.25],[23.375,35.125],[23.5,35.125],[23.5,35.25],[23.375,35.25]],"center":[23.425,35.2],"bounds":[[23.375,35.125],[23.5,35.25]]},{"id":"Bf82","area":177,"ore":"gold","coords":[[23.625,35.25],[23.625,35.125],[23.75,35.125],[23.75,35.25],[23.625,35.25]],"center":[23.675,35.2],"bounds":[[23.625,35.125],[23.75,35.25]]},{"id":"Bc82","area":177,"ore":"gold","coords":[[23.25,35.125],[23.375,35.125],[23.375,35.25],[23.25,35.25],[23.25,35.125]],"center":[23.3,35.175],"bounds":[[23.25,35.125],[23.375,35.25]]},{"id":"Bf81","area":177,"ore":"gold","coords":[[23.625,35.125],[23.625,35.0],[23.75,35.0],[23.75,35.125],[23.625,35.125]],"center":[23.675,35.075],"bounds":[[23.625,35.0],[23.75,35.125]]},{"id":"Be81","area":177,"ore":"gold","coords":[[23.625,35.0],[23.625,35.125],[23.5,35.125],[23.5,35.0],[23.625,35.0]],"center":[23.575,35.05],"bounds":[[23.5,35.0],[23.625,35.125]]},{"id":"Cf73","area":132,"ore":"gold","coords":[[24.716667,34.125],[24.716667,34.033333],[24.675,34.033333],[24.675,34.125],[24.625,34.125],[24.625,34.0],[24.75,34.0],[24.75,34.125],[24.716667,34.125]],"center":[24.694445,34.076852],"bounds":[[24.625,34.0],[24.75,34.125]]},{"id":"Cf75","area":175,"ore":"gold","coords":[[24.625,34.375],[24.625,34.25],[24.75,34.25],[24.75,34.375],[24.625,34.375]],"center":[24.675,34.325],"bounds":[[24.625,34.25],[24.75,34.375]]},{"id":"Cf72","area":175,"ore":"gold","coords":[[24.625,34.0],[24.625,33.875],[24.75,33.875],[24.75,34.0],[24.625,34.0]],"center":[24.675,33.95],"bounds":[[24.625,33.875],[24.75,34.0]]},{"id":"Cf74","area":140,"ore":"gold","coords":[[24.675,34.125],[24.675,34.200451],[24.716667,34.2],[24.716667,34.125],[24.75,34.125],[24.75,34.25],[24.625,34.25],[24.625,34.125],[24.675,34.125]],"center":[24.689815,34.169495],"bounds":[[24.625,34.125],[24.75,34.25]]},{"id":"Cg74","area":175,"ore":"gold","coords":[[24.875,34.125],[24.875,34.25],[24.75,34.25],[24.75,34.125],[24.875,34.125]],"center":[24.825,34.175],"bounds":[[24.75,34.125],[24.875,34.25]]},{"id":"Cg75","area":175,"ore":"gold","coords":[[24.875,34.25],[24.875,34.375],[24.75,34.375],[24.75,34.25],[24.875,34.25]],"center":[24.825,34.3],"bounds":[[24.75,34.25],[24.875,34.375]]},{"id":"Cg73","area":175,"ore":"gold","coords":[[24.75,34.125],[24.75,34.0],[24.875,34.0],[24.875,34.125],[24.75,34.125]],"center":[24.8,34.075],"bounds":[[24.75,34.0],[24.875,34.125]]},{"id":"Cg72","area":175,"ore":"gold","coords":[[24.75,34.0],[24.75,33.875],[24.875,33.875],[24.875,34.0],[24.75,34.0]],"center":[24.8,33.95],"bounds":[[24.75,33.875],[24.875,34.0]]},{"id":"Bb82","area":29,"ore":"gold","coords":[[23.163534,35.167744],[23.162585,35.25],[23.125,35.25],[23.125,35.196017],[23.163534,35.167744]],"center":[23.147931,35.206301],"bounds":[[23.125,35.167744],[23.163534,35.25]]},{"id":"Ba82","area":23,"ore":"gold","coords":[[23.051395,35.25],[23.125,35.196017],[23.125,35.25],[23.051395,35.25]],"center":[23.088197,35.236504],"bounds":[[23.051395,35.196017],[23.125,35.25]]},{"id":"Eb71","area":173,"ore":"gold","coords":[[26.125,33.875],[26.125,33.75],[26.25,33.75],[26.25,33.875],[26.125,33.875]],"center":[26.175,33.825],"bounds":[[26.125,33.75],[26.25,33.875]]},{"id":"Eb68","area":104,"ore":"gold","coords":[[26.125,33.45],[26.125,33.375],[26.25,33.375],[26.25,33.45],[26.125,33.45]],"center":[26.175,33.42],"bounds":[[26.125,33.375],[26.25,33.45]]},{"id":"Db74","area":174,"ore":"gold","coords":[[25.125,34.25],[25.125,34.125],[25.25,34.125],[25.25,34.25],[25.125,34.25]],"center":[25.175,34.2],"bounds":[[25.125,34.125],[25.25,34.25]]},{"id":"Da74","area":175,"ore":"gold","coords":[[25.125,34.125],[25.125,34.25],[25.0,34.25],[25.0,34.125],[25.125,34.125]],"center":[25.075,34.175],"bounds":[[25.0,34.125],[25.125,34.25]]},{"id":"Df72","area":174,"ore":"gold","coords":[[25.625,34.0],[25.625,33.875],[25.75,33.875],[25.75,34.0],[25.625,34.0]],"center":[25.675,33.95],"bounds":[[25.625,33.875],[25.75,34.0]]},{"id":"Cf79","area":175,"ore":"gold","coords":[[24.625,34.875],[24.625,34.75],[24.75,34.75],[24.75,34.875],[24.625,34.875]],"center":[24.675,34.825],"bounds":[[24.625,34.75],[24.75,34.875]]},{"id":"Ce79","area":175,"ore":"gold","coords":[[24.625,34.75],[24.625,34.875],[24.5,34.875],[24.5,34.75],[24.625,34.75]],"center":[24.575,34.8],"bounds":[[24.5,34.75],[24.625,34.875]]},{"id":"Cf78","area":175,"ore":"gold","coords":[[24.625,34.75],[24.625,34.625],[24.75,34.625],[24.75,34.75],[24.625,34.75]],"center":[24.675,34.7],"bounds":[[24.625,34.625],[24.75,34.75]]},{"id":"Ce80","area":175,"ore":"gold","coords":[[24.625,34.875],[24.625,35.0],[24.5,35.0],[24.5,34.875],[24.625,34.875]],"center":[24.575,34.925],"bounds":[[24.5,34.875],[24.625,35.0]]},{"id":"Ec72","area":173,"ore":"gold","coords":[[26.251505,34.0],[26.37501,33.904601],[26.375,34.0],[26.251505,34.0]],"center":[26.313255,33.97615],"bounds":[[26.251505,33.904601],[26.37501,34.0]]},{"id":"Ee72","area":172,"ore":"gold","coords":[[26.597177,33.934194],[26.500008,33.897005],[26.5,33.875],[26.625,33.875],[26.625014,33.934009],[26.597177,33.934194]],"center":[26.574063,33.908234],"bounds":[[26.5,33.875],[26.625014,33.934194]]},{"id":"Eb73","area":173,"ore":"gold","coords":[[26.155371,34.125],[26.250001,34.001832],[26.25,34.125],[26.155371,34.125]],"center":[26.202686,34.094208],"bounds":[[26.155371,34.001832],[26.250001,34.125]]},{"id":"Ea74","area":173,"ore":"gold","coords":[[26.057396,34.125],[26.057566,34.25],[26.0,34.25],[26.0,34.125],[26.057396,34.125]],"center":[26.034472,34.175],"bounds":[[26.0,34.125],[26.057566,34.25]]},{"id":"Ce74","area":174,"ore":"gold","coords":[[24.624872,34.249787],[24.500344,34.249787],[24.500344,34.125161],[24.624872,34.125161],[24.624872,34.249787]],"center":[24.575061,34.199937],"bounds":[[24.500344,34.125161],[24.624872,34.249787]]}];

    let selectionMode = 'single'; // 'single' | 'compare'
    let selectedIds = [GOLD_BLOCKS[0]?.id].filter(Boolean);
    let map, polygonsLayer = {}, overlaysGroup;

    function initMap() {
      map = L.map('map', { center: [25.5, 34.0], zoom: 6 });
      L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        attribution: 'Esri World Imagery',
        maxZoom: 18
      }).addTo(map);

      overlaysGroup = L.layerGroup().addTo(map);

      GOLD_BLOCKS.forEach((b) => {
        const poly = L.polygon(b.coords, {
          color: '#64748b',
          weight: 1.2,
          fillColor: '#94a3b8',
          fillOpacity: 0.14
        }).addTo(map);

        poly.bindTooltip(`<strong>${b.id}</strong> | المساحة: ${b.area} | الخام: ${b.ore}`, { sticky: true });
        poly.on('click', () => handleBlockClick(b.id));
        polygonsLayer[b.id] = poly;
      });

      syncFieldDefaultsWithBlock();
      updateAll();
    }

    function setMode(mode) {
      selectionMode = mode;
      document.getElementById('mode-single').classList.toggle('active', mode === 'single');
      document.getElementById('mode-compare').classList.toggle('active', mode === 'compare');
      if (mode === 'single' && selectedIds.length > 1) {
        selectedIds = [selectedIds[0]];
      }
      updateAll();
    }

    function toggleDropdown() {
      const panel = document.getElementById('dropdown-panel');
      const btn = document.getElementById('picker-btn');
      const isOpen = panel.classList.toggle('open');
      btn.classList.toggle('open', isOpen);
      if (isOpen) {
        document.getElementById('block-search').focus();
        renderBlockList();
      }
    }

    document.addEventListener('click', (e) => {
      const wrapper = document.querySelector('.picker-wrapper');
      if (wrapper && !wrapper.contains(e.target)) {
        document.getElementById('dropdown-panel').classList.remove('open');
        document.getElementById('picker-btn').classList.remove('open');
      }
    });

    function clearSelection() {
      selectedIds = [];
      updateAll();
    }

    function handleBlockClick(id) {
      if (selectionMode === 'single') {
        selectedIds = [id];
        document.getElementById('dropdown-panel').classList.remove('open');
        document.getElementById('picker-btn').classList.remove('open');
      } else {
        if (selectedIds.includes(id)) {
          selectedIds = selectedIds.filter((x) => x !== id);
        } else {
          if (selectedIds.length >= 2) {
            selectedIds = [selectedIds[1], id];
          } else {
            selectedIds.push(id);
          }
        }
      }
      syncFieldDefaultsWithBlock();
      updateAll();
    }

    function syncFieldDefaultsWithBlock() {
      const b = GOLD_BLOCKS.find((x) => x.id === selectedIds[0]);
      if (!b || !b.center) return;
      const [lat, lon] = b.center;
      document.getElementById('inp-quartz').value = `${lat.toFixed(6)}, ${lon.toFixed(6)}`;
      document.getElementById('inp-trench').value = `${(lat - 0.01).toFixed(6)},${(lon - 0.015).toFixed(6)} -> ${(lat + 0.01).toFixed(6)},${(lon + 0.015).toFixed(6)}`;
      document.getElementById('inp-access').value = `${(lat - 0.03).toFixed(6)},${(lon - 0.04).toFixed(6)} -> ${(lat + 0.03).toFixed(6)},${(lon + 0.04).toFixed(6)}`;
    }

    function renderBlockList() {
      const q = (document.getElementById('block-search').value || '').trim().toLowerCase();
      const listEl = document.getElementById('blocks-grid-list');
      const filtered = GOLD_BLOCKS.filter((b) => b.id.toLowerCase().includes(q) || String(b.area).includes(q));

      listEl.innerHTML = filtered.map((b) => {
        let cls = 'block-item-btn';
        let badge = '';
        if (selectedIds[0] === b.id) { cls += ' active-a'; badge = ' (1)'; }
        else if (selectedIds[1] === b.id) { cls += ' active-b'; badge = ' (2)'; }
        return `
          <button type="button" class="${cls}" onclick="handleBlockClick('${b.id}')">
            <span class="block-item-id">${b.id}${badge}</span>
            <span class="block-item-meta">مساحة: ${b.area}</span>
          </button>
        `;
      }).join('');
    }

    function renderChips() {
      const chipsEl = document.getElementById('selected-chips');
      const labelEl = document.getElementById('picker-label');

      if (selectedIds.length === 0) {
        labelEl.textContent = selectionMode === 'single'
          ? 'اختر بلوكاً من القائمة (267 بلوك متاح)'
          : 'اختر بلوكين للمقارنة (0 / 2 محدد)';
        chipsEl.innerHTML = '';
        return;
      }

      if (selectionMode === 'single') {
        labelEl.textContent = `البلوك المختار: ${selectedIds[0]}`;
      } else {
        labelEl.textContent = `المقارنة (${selectedIds.length} / 2): ${selectedIds.join(' × ')}`;
      }

      chipsEl.innerHTML = selectedIds.map((id, idx) => {
        const cls = idx === 0 ? 'chip-a' : 'chip-b';
        return `<span class="chip ${cls}">بلوك ${idx + 1}: ${id} <button type="button" onclick="event.stopPropagation(); removeId('${id}')">×</button></span>`;
      }).join('');
    }

    function removeId(id) {
      selectedIds = selectedIds.filter((x) => x !== id);
      updateAll();
    }

    function updatePolygonsAndFocus() {
      const activeBounds = [];

      Object.keys(polygonsLayer).forEach((id) => {
        const poly = polygonsLayer[id];
        if (selectedIds[0] === id) {
          poly.setStyle({ color: '#b45309', weight: 3, fillColor: '#f59e0b', fillOpacity: 0.35 });
          poly.bringToFront();
          activeBounds.push(...GOLD_BLOCKS.find((b) => b.id === id).coords);
        } else if (selectedIds[1] === id) {
          poly.setStyle({ color: '#1d4ed8', weight: 3, fillColor: '#3b82f6', fillOpacity: 0.35 });
          poly.bringToFront();
          activeBounds.push(...GOLD_BLOCKS.find((b) => b.id === id).coords);
        } else {
          poly.setStyle({ color: '#64748b', weight: 1.1, fillColor: '#94a3b8', fillOpacity: 0.12 });
        }
      });

      refreshMapOverlays();

      if (activeBounds.length > 0) {
        map.fitBounds(activeBounds, { padding: [45, 45], maxZoom: 11 });
        document.getElementById('map-focus-info').textContent = `التركيز الحالي على البلوكات: ${selectedIds.join(' و ')}`;
      } else {
        document.getElementById('map-focus-info').textContent = 'عرض كامل لقاعدة البلوكات (267 بلوك)';
      }
    }

    function parsePair(str) {
      const parts = str.split(',').map((s) => parseFloat(s.trim()));
      if (parts.length === 2 && !Number.isNaN(parts[0]) && !Number.isNaN(parts[1])) return parts;
      return null;
    }

    function parseLine(str) {
      const segments = str.split('->').map((s) => parsePair(s)).filter(Boolean);
      return segments.length >= 2 ? segments : null;
    }

    function refreshMapOverlays() {
      overlaysGroup.clearLayers();
      const qPt = parsePair(document.getElementById('inp-quartz').value);
      const trenchPts = parseLine(document.getElementById('inp-trench').value);
      const accessPts = parseLine(document.getElementById('inp-access').value);

      if (qPt) {
        L.circleMarker(qPt, { radius: 7, color: '#065f46', fillColor: '#10b981', fillOpacity: 0.9 })
          .bindPopup('<strong>نقطة كوارتز (Quartz Target)</strong>')
          .addTo(overlaysGroup);
      }
      if (trenchPts) {
        L.polyline(trenchPts, { color: '#dc2626', weight: 3, dashArray: '6, 5' })
          .bindPopup('<strong>خط حفر / خندق مقترح</strong>')
          .addTo(overlaysGroup);
      }
      if (accessPts) {
        L.polyline(accessPts, { color: '#059669', weight: 2.5 })
          .bindPopup('<strong>مسار الدخول والخروج</strong>')
          .addTo(overlaysGroup);
      }
    }

    function renderGeologyAndComparison() {
      const chosen = selectedIds.map((id) => GOLD_BLOCKS.find((b) => b.id === id)).filter(Boolean);
      const imgEl = document.getElementById('stage-image-content');
      const gisEl = document.getElementById('stage-gis-content');
      const compEl = document.getElementById('comparison-container');
      const gemEl = document.getElementById('gemini-summary-text');

      if (chosen.length === 0) {
        imgEl.innerHTML = '<p class="muted-note">اختر بلوكاً لعرض تحليل الصور الفضائية.</p>';
        gisEl.innerHTML = '<p class="muted-note">اختر بلوكاً لعرض إحداثيات وبيانات GIS.</p>';
        compEl.innerHTML = '';
        gemEl.textContent = 'لم يتم تحديد أي بلوك بعد. اختر بلوكاً واحداً أو بلوكين من الشريط العلوي لتوليد التقرير المختصر.';
        return;
      }

      const b1 = chosen[0];
      const b2 = chosen[1] || null;

      imgEl.innerHTML = `
        <ul>
          <li><strong>الهدف الأساسي (${b1.id}):</strong> فحص التباين الطيفي والنطاقات الصخرية وتراكيب الصدوع/العروق المحتملة.</li>
          <li><strong>المؤشرات السطحية:</strong> رصد تجمعات الكوارتز السطحية ومسارات الأودية المجاورة للحدود.</li>
          ${b2 ? `<li><strong>مقارنة مع (${b2.id}):</strong> مقارنة الامتداد الطيفي وتوزيع التراكيب بين البلوكين.</li>` : ''}
        </ul>
      `;

      gisEl.innerHTML = `
        <ul>
          <li><strong>البلوك ${b1.id}:</strong> المركز (${b1.center[0]}, ${b1.center[1]}) — المساحة: <strong>${b1.area}</strong> — عدد النقاط: ${b1.coords.length}.</li>
          ${b2
            ? `<li><strong>البلوك ${b2.id}:</strong> المركز (${b2.center[0]}, ${b2.center[1]}) — المساحة: <strong>${b2.area}</strong> — عدد النقاط: ${b2.coords.length}.</li>`
            : `<li><strong>النطاق الجغرافي:</strong> عرض بين ${b1.bounds[0][0]}°N و ${b1.bounds[1][0]}°N، وطول بين ${b1.bounds[0][1]}°E و ${b1.bounds[1][1]}°E.</li>`}
        </ul>
      `;

      const rows = [
        ['رمز البلوك (Index)', b1.id, b2 ? b2.id : '—'],
        ['الخام (Ore)', b1.ore, b2 ? b2.ore : '—'],
        ['المساحة (Area)', b1.area, b2 ? b2.area : '—'],
        ['إحداثيات المركز (Lat, Lon)', `${b1.center[0]}, ${b1.center[1]}`, b2 ? `${b2.center[0]}, ${b2.center[1]}` : '—'],
        ['عدد نقاط المضلع', b1.coords.length, b2 ? b2.coords.length : '—']
      ];

      compEl.innerHTML = `
        <table class="comparison-table">
          <thead>
            <tr>
              <th>البند الفني</th>
              <th>البلوك الأول (${b1.id})</th>
              <th>${b2 ? `البلوك الثاني (${b2.id})` : 'المقارنة'}</th>
            </tr>
          </thead>
          <tbody>
            ${rows.map((r) => `<tr><td><strong>${r[0]}</strong></td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join('')}
          </tbody>
        </table>
      `;

      if (!b2) {
        gemEl.textContent = `البلوك ${b1.id} (مساحة ${b1.area}، خام ${b1.ore}) يقع حول (${b1.center[0]}°N, ${b1.center[1]}°E). يُنصح بالبدء بتحقيق نقطة الكوارتز المحددة على الخريطة، ثم توجيه خط الحفر/الخنادق عمودياً على اتجاه العروق الملحوظ وتثبيت مسار الدخول والخروج قبل بدء الحفر الفعلي.`;
      } else {
        const areaDiff = Math.abs(b1.area - b2.area);
        const larger = b1.area >= b2.area ? b1.id : b2.id;
        gemEl.textContent = `مقارنة البلوك ${b1.id} (مساحة ${b1.area}) مع البلوك ${b2.id} (مساحة ${b2.area}) تُظهر فرق مساحة قدره ${areaDiff} لصالح ${larger}. يُنصح بإعطاء الأولوية الميدانية للبلوك الأسهل من حيث مسار الدخول والخروج مع مطابقة شواهد الكوارتز وخطوط الحفر في ملف KML قبل النزول الميداني.`;
      }
    }

    function updateAll() {
      renderChips();
      renderBlockList();
      updatePolygonsAndFocus();
      renderGeologyAndComparison();
    }

    function buildKML() {
      const chosen = selectedIds.length > 0
        ? selectedIds.map((id) => GOLD_BLOCKS.find((b) => b.id === id)).filter(Boolean)
        : [GOLD_BLOCKS[0]];

      const qPt = parsePair(document.getElementById('inp-quartz').value) || chosen[0].center;
      const trenchPts = parseLine(document.getElementById('inp-trench').value) || [
        [chosen[0].center[0] - 0.01, chosen[0].center[1] - 0.015],
        [chosen[0].center[0] + 0.01, chosen[0].center[1] + 0.015]
      ];
      const accessPts = parseLine(document.getElementById('inp-access').value) || [
        [chosen[0].center[0] - 0.03, chosen[0].center[1] - 0.04],
        [chosen[0].center[0] + 0.03, chosen[0].center[1] + 0.04]
      ];

      const blockPlacemarks = chosen.map((b) => {
        const ring = b.coords.map(([lat, lon]) => `${lon},${lat},0`).join(' ');
        return `
      <Placemark>
        <name>Block ${b.id} (Area: ${b.area})</name>
        <description>Ore: ${b.ore} | Area: ${b.area}</description>
        <Polygon>
          <outerBoundaryIs><LinearRing><coordinates>${ring}</coordinates></LinearRing></outerBoundaryIs>
        </Polygon>
      </Placemark>`;
      }).join('');

      const trenchCoords = trenchPts.map(([lat, lon]) => `${lon},${lat},0`).join(' ');
      const accessCoords = accessPts.map(([lat, lon]) => `${lon},${lat},0`).join(' ');

      return `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Abro Al-Gabal Geological Survey - ${chosen.map((b) => b.id).join('_')}</name>
    <Folder>
      <name>Selected Blocks</name>
      ${blockPlacemarks}
    </Folder>
    <Folder>
      <name>Quartz Points</name>
      <Placemark>
        <name>Q-01 Quartz Target</name>
        <Point><coordinates>${qPt[1]},${qPt[0]},0</coordinates></Point>
      </Placemark>
    </Folder>
    <Folder>
      <name>Trench / Drilling Lines</name>
      <Placemark>
        <name>Trench Line 01</name>
        <LineString><coordinates>${trenchCoords}</coordinates></LineString>
      </Placemark>
    </Folder>
    <Folder>
      <name>Access - Entry &amp; Exit</name>
      <Placemark>
        <name>Entry to Exit Route</name>
        <LineString><coordinates>${accessCoords}</coordinates></LineString>
      </Placemark>
    </Folder>
  </Document>
</kml>`;
    }

    function downloadKML() {
      const kml = buildKML();
      const blob = new Blob([kml], { type: 'application/vnd.google-earth.kml+xml;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `geological_survey_${selectedIds.join('_') || 'blocks'}.kml`;
      a.click();
      URL.revokeObjectURL(url);
    }

    function downloadPDF() {
      const element = document.getElementById('report-root');
      const opt = {
        margin: 8,
        filename: `geological_report_${selectedIds.join('_') || 'blocks'}.pdf`,
        image: { type: 'jpeg', quality: 0.96 },
        html2canvas: { scale: 2, useCORS: true },
        jsPDF: { unit: 'mm', format: 'a4', orientation: 'landscape' }
      };
      html2pdf().set(opt).from(element).save();
    }

    window.addEventListener('DOMContentLoaded', initMap);
  </script>
</body>
</html>
