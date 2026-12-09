CSS_START_MARKER
.bm-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:12px 0}
.bm-box{background:var(--bm-card);color:var(--bm-text);border:1px solid var(--bm-border);border-top:5px solid var(--bm-text-heading);border-radius:8px;padding:14px 16px;break-inside:avoid;page-break-inside:avoid}
.bm-box h4{margin:0 0 4px;font:700 14px 'Segoe UI',Arial,sans-serif;color:var(--bm-muted);text-transform:uppercase;letter-spacing:.35px}
.bm-big{font:800 30px 'Segoe UI',Arial,sans-serif;line-height:1.15;color:var(--bm-text);font-variant-numeric:tabular-nums}
.bm-sub{font-size:12.5px;color:var(--bm-muted);margin:6px 0 10px}
.bm-b{display:inline-block;font:700 11.5px 'Segoe UI',Arial,sans-serif;padding:3px 10px;border-radius:99px;background:var(--bm-panel);color:var(--bm-text)}
.bm-b.ok{background:var(--bm-success-bg);color:var(--bm-success-text)}
.bm-b.bad{background:var(--bm-error-bg);color:var(--bm-error-text)}
.bm-b.warn{background:var(--bm-warning-bg);color:var(--bm-warning-text)}
.bm-crit{font-size:12px;border-top:1px dashed var(--bm-border);padding-top:7px;margin:6px 0 10px;color:var(--bm-muted)}
.bm-callout{background:var(--bm-info-bg);border:1px solid var(--bm-border);border-left:5px solid var(--bm-text-heading);border-radius:6px;padding:10px 14px;margin:10px 0;font-size:13px;break-inside:avoid;page-break-inside:avoid}
.bm-callout.ok{background:var(--bm-success-bg);border-left-color:var(--bm-success-border);color:var(--bm-success-text)}
.bm-callout.bad{background:var(--bm-error-bg);border-left-color:var(--bm-error-border);color:var(--bm-error-text)}
.bm-t{border-collapse:collapse;width:100%;font:12px 'Segoe UI',Arial,sans-serif;color:var(--bm-text);background:var(--bm-table-body-bg);margin:6px 0 12px;font-variant-numeric:tabular-nums}
.bm-t thead{display:table-header-group}
.bm-t tr{break-inside:avoid;page-break-inside:avoid}
.bm-t th{background:var(--bm-table-header-bg);color:var(--bm-table-header-text);padding:8px 10px;text-align:right;font-weight:700;letter-spacing:.2px;border:1px solid var(--bm-table-header-bg)}
.bm-t td{border-bottom:1px solid var(--bm-table-border);border-left:1px solid var(--bm-table-border);border-right:1px solid var(--bm-table-border);padding:6px 10px;text-align:right}
.bm-t tbody tr:nth-child(even){background:var(--bm-table-zebra)}
.bm-t th:first-child,.bm-t td:first-child{text-align:left}
.ok{color:var(--bm-success-text);font-weight:700}
.bad{color:var(--bm-error-text);font-weight:700}
.bm-diag{background:var(--bm-card);border:1px solid var(--bm-border);border-radius:8px;padding:10px;margin:8px 0 12px;text-align:center;break-inside:avoid;page-break-inside:avoid}
CSS_END_MARKER
WORKSPACE_START_MARKER
[data-testid="stMetric"]{background:var(--bm-card);border:1px solid var(--bm-table-border);border-top:3px solid var(--bm-text-heading);border-radius:8px;padding:10px 14px;box-shadow:var(--bm-shadow)}
[data-testid="stMetricLabel"]{font-weight:600;color:var(--bm-muted)}
[data-testid="stMetricValue"]{color:var(--bm-text-heading);font-weight:800}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:10px !important}
.stButton>button,.stDownloadButton>button{border-radius:7px;font-weight:600}
[data-baseweb="tab-list"]{gap:6px}
[data-baseweb="tab"]{border-radius:7px 7px 0 0;padding:8px 14px;font-weight:600}
WORKSPACE_END_MARKER
PRINT_START_MARKER
*{box-sizing:border-box;-webkit-print-color-adjust:exact !important;print-color-adjust:exact !important}
body{font:12.5px/1.45 'Segoe UI',Arial,Helvetica,sans-serif;color:var(--bm-text);margin:0;padding:24px 28px;background:var(--bm-secondary)}
.bm-sheet{max-width:1040px;margin:0 auto;background:var(--bm-card);padding:26px 30px;border:1px solid var(--bm-border);border-radius:8px;box-shadow:var(--bm-shadow)}
.bm-head{display:flex;justify-content:space-between;align-items:center;gap:16px;border-bottom:3px solid var(--bm-link);padding-bottom:12px;margin-bottom:16px}
.bm-head-mid{flex:1;text-align:center}
.bm-doc-tag{font:700 10px 'Segoe UI',Arial,sans-serif;letter-spacing:.9px;text-transform:uppercase;color:var(--bm-muted);margin-bottom:3px}
.bm-head img{max-height:48px}
h1{font:800 20px 'Segoe UI',Arial,sans-serif;margin:0;color:var(--bm-text-heading)}
h2{font:700 14px 'Segoe UI',Arial,sans-serif;margin:18px 0 8px;padding:5px 10px;background:var(--bm-info-bg);border-left:5px solid var(--bm-link);border-bottom:1px solid var(--bm-border);color:var(--bm-text-heading);break-after:avoid;page-break-after:avoid}
.bm-meta-strip{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:11px;color:var(--bm-muted);background:var(--bm-info-bg);border:1px solid var(--bm-border);border-radius:6px;padding:6px 12px;margin-bottom:14px}
.bm-info{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px 18px;margin-bottom:12px;background:var(--bm-info-bg);border:1px solid var(--bm-table-border);border-radius:6px;padding:12px 14px;break-inside:avoid;page-break-inside:avoid}
.bm-info div{font-size:12.5px;font-weight:600;color:var(--bm-text)}
.bm-info span{color:var(--bm-muted);font-size:10.5px;font-weight:700;text-transform:uppercase;letter-spacing:.35px;display:block;margin-bottom:1px}
.bm-sign{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-top:30px;break-inside:avoid;page-break-inside:avoid}
.bm-sign div{border:1px solid var(--bm-table-border);border-top:3px solid var(--bm-text-heading);border-radius:6px;padding:28px 12px 10px;font-size:11.5px;background:var(--bm-card);color:var(--bm-text)}
.bm-sign b{color:var(--bm-text-heading);font-size:12.5px}
.bm-foot{margin-top:22px;border-top:2px solid var(--bm-border);padding-top:8px;font-size:10.5px;color:var(--bm-muted);display:flex;justify-content:space-between;gap:12px}
.bm-toolbar{max-width:1040px;margin:0 auto 12px;display:flex;justify-content:space-between;align-items:center}
.bm-btn{font:700 13px 'Segoe UI',Arial,sans-serif;background:var(--bm-button-bg);color:var(--bm-button-text);border:0;border-radius:6px;padding:9px 18px;cursor:pointer}
.bm-btn:hover{background:var(--bm-button-hover)}
@page{size:A4 portrait;margin:12mm 11mm 14mm 11mm}
@media print{
  body{margin:0;padding:0;background:var(--bm-secondary)}
  .bm-sheet{max-width:none;border:0;border-radius:0;box-shadow:none;padding:0}
  .bm-noprint{display:none !important}
  svg{max-width:100% !important;break-inside:avoid;page-break-inside:avoid}
}
@page { size: A4 landscape; margin: 12mm; }
table { width: 100%; border-collapse: collapse; font-size: 9pt; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
h2 { page-break-after: avoid; }
PRINT_END_MARKER

