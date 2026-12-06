
import { useMemo, useState } from "react";
import {
  LayoutDashboard,
  FileUp,
  FileText,
  Activity,
  AlertTriangle,
  ClipboardCheck,
  Download,
  Settings,
  Search,
  Bell,
  FileSpreadsheet,
  FileJson,
  Trash2,
  CheckCircle2,
  ShieldCheck,
  LoaderCircle,
  FolderOpen,
  ArrowUpRight,
  Menu,
  X,
} from "lucide-react";

import {
  analyzeTenderPack,
  uploadTenderPack,
  exportTenderPack,
} from "./services/api";

import "./App.css";

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Upload Tender", icon: FileUp },
  { name: "Analysis Overview", icon: Activity },
  { name: "Pump Specifications", icon: FileText },
  { name: "Procurement Line Items", icon: FileSpreadsheet },
  { name: "Bidding Conditions", icon: ClipboardCheck },
  { name: "Conflicts & Missing", icon: AlertTriangle },
  { name: "Revision Impact", icon: Activity },
  { name: "Reports", icon: Download },
];

const acceptedExtensions = [
  ".pdf", ".xlsx", ".xls", ".png", ".jpg", ".jpeg",
];

function getArray(data, key) {
  const value = data?.[key];
  return Array.isArray(value) ? value : [];
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "Not stated";
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
}

function EmptyState({ text }) {
  return (
    <div className="empty-state">
      <div>
        <FolderOpen size={27} />
      </div>
      <p>{text}</p>
    </div>
  );
}

function SummaryValue({ label, value }) {
  return (
    <div className="summary-value">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function escapeHtml(value) {
  return String(value ?? "Not stated").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[character]));
}

function downloadSnapshot(data) {
  if (!data || typeof data !== "object") return;

  const technical = data.technical_analysis || {};
  const bidding = data.bidding_analysis || {};
  const conflictAnalysis = technical.conflict_analysis || {};
  const revision = data.revision_analysis?.impact_summary || {};
  const pumps = Array.isArray(technical.pumps) ? technical.pumps : [];
  const conditions = Array.isArray(bidding.conditions) ? bidding.conditions : [];
  const rawConflicts = [
    ...(Array.isArray(conflictAnalysis.conflicts) ? conflictAnalysis.conflicts : []),
    ...(Array.isArray(conflictAnalysis.unresolved_discrepancies)
      ? conflictAnalysis.unresolved_discrepancies
      : []),
  ];
  const comparisons = Array.isArray(revision.comparisons) ? revision.comparisons : [];

  const revisionMatches = (issue) => {
    const issueField = String(issue.field || issue.parameter || "").trim().toLowerCase();
    const issuePump = String(issue.pump_id || "").trim().toLowerCase();
    if (!issueField) return null;

    for (const report of comparisons) {
      for (const change of Array.isArray(report.changes) ? report.changes : []) {
        const changeField = String(change.field || "").trim().toLowerCase();
        const changePump = String(change.pump_id || change.pump || change.requirement_id || "").trim().toLowerCase();
        const samePump = !issuePump || !changePump || issuePump === changePump || issuePump.includes(changePump) || changePump.includes(issuePump);
        if (changeField === issueField && samePump && String(change.status || "").toLowerCase() === "changed") {
          return { report, change };
        }
      }
    }
    return null;
  };

  const explainedConflicts = [];
  const manualReviewConflicts = [];
  rawConflicts.forEach((issue) => {
    const match = revisionMatches(issue);
    if (match) explainedConflicts.push({ issue, match });
    else manualReviewConflicts.push(issue);
  });

  const normalizeCondition = (value) => String(value || "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .replace(/[.:;,]+$/g, "")
    .trim();
  const conditionCounts = new Map();
  conditions.forEach((item) => {
    const key = normalizeCondition(item.condition || item.value || item.description);
    if (key) conditionCounts.set(key, (conditionCounts.get(key) || 0) + 1);
  });

  const summaryCards = [
    ["Documents processed", data.total_documents ?? "—"],
    ["Technical requirements", technical.total_requirements ?? "—"],
    ["Identified pumps", technical.total_identified_pumps ?? pumps.length],
    ["Bidding conditions", bidding.total_conditions ?? conditions.length],
    ["Unresolved review items", manualReviewConflicts.length],
    ["Revision comparisons", comparisons.length],
  ];
  const summaryHtml = summaryCards.map(([label, value]) => `
    <div class="metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>
  `).join("");

  const pumpHtml = pumps.map((pump) => {
    return Object.entries(pump.specifications || {}).flatMap(([field, entries]) => {
      const values = Array.isArray(entries) ? entries : [entries];
      return values.map((entry) => {
        const record = entry && typeof entry === "object" ? entry : { value: entry };
        const source = record.source || record.filename || record.document || "—";
        const location = record.page_number ? ` · Page ${record.page_number}` : record.sheet_name ? ` · Sheet ${record.sheet_name}` : "";
        return `<tr><td>${escapeHtml(pump.pump_id || "Unidentified pump")}</td><td>${escapeHtml(field)}</td><td>${escapeHtml(record.value ?? record.extracted_value)}</td><td>${escapeHtml(source + location)}</td></tr>`;
      });
    }).join("");
  }).join("");

  const conditionHtml = conditions.map((item) => {
    const condition = item.condition || item.value || item.description;
    const key = normalizeCondition(condition);
    const repeated = key && conditionCounts.get(key) > 1;
    const source = item.source || item.filename || "—";
    return `<tr><td>${escapeHtml(condition)}${repeated ? '<br><span class="tag">Repeated condition — also listed in another source</span>' : ""}</td><td>${escapeHtml(item.category || "—")}</td><td>${escapeHtml(item.priority || "Needs review")}</td><td>${escapeHtml(source)}</td></tr>`;
  }).join("");

  const getIssueValues = (issue) => {
    const values = issue.values || issue.value_groups || issue.conflicting_values || issue.different_values || [];
    if (Array.isArray(values)) return values;
    if (values && typeof values === "object") return Object.entries(values).map(([value, details]) => ({ value, ...(details && typeof details === "object" ? details : {}) }));
    return [];
  };
  const sourceText = (entry, issue) => {
    if (!entry || typeof entry !== "object") return issue.sources || issue.source_documents || issue.source || "Source not provided";
    const sources = entry.sources || entry.source_documents || entry.documents || entry.source || [];
    if (Array.isArray(sources)) return sources.map((source) => {
      if (typeof source === "string") return source;
      return [source.source || source.filename || source.document || source.name, source.page_number ? `Page ${source.page_number}` : "", source.sheet_name ? `Sheet ${source.sheet_name}` : ""].filter(Boolean).join(" · ");
    }).filter(Boolean).join("; ") || "Source not provided";
    return typeof sources === "string" ? sources : "Source not provided";
  };
  const issueRows = (issue) => {
    const values = getIssueValues(issue);
    if (!values.length) {
      return `<tr><td>${escapeHtml(issue.pump_id || "—")}</td><td>${escapeHtml(issue.field || issue.parameter || "Requirement discrepancy")}</td><td>${escapeHtml(issue.message || issue.description || "Different extracted values require human verification.")}</td><td>${escapeHtml(sourceText(null, issue))}</td></tr>`;
    }
    return values.map((entry) => {
      const value = entry && typeof entry === "object" ? (entry.value ?? entry.extracted_value ?? entry.display_value ?? "Not stated") : entry;
      return `<tr><td>${escapeHtml(issue.pump_id || "—")}</td><td>${escapeHtml(issue.field || issue.parameter || "Requirement discrepancy")}</td><td>${escapeHtml(value)}</td><td>${escapeHtml(sourceText(entry, issue))}</td></tr>`;
    }).join("");
  };
  const manualReviewHtml = manualReviewConflicts.map(issueRows).join("");
  const explainedHtml = explainedConflicts.map(({ issue, match }) => `
    <tr><td>${escapeHtml(issue.pump_id || "—")}</td><td>${escapeHtml(issue.field || issue.parameter || "Requirement")}</td><td>${escapeHtml(match.change.original_value)}</td><td>${escapeHtml(match.change.revised_value)}</td><td>${escapeHtml(match.report.revision_document || "Corrigendum")}</td></tr>
  `).join("");

  const revisionHtml = comparisons.flatMap((report) =>
    (Array.isArray(report.changes) ? report.changes : []).map((change) => `
      <tr><td>${escapeHtml(report.original_document || "Original tender")} → ${escapeHtml(report.revision_document || "Revision")}</td><td>${escapeHtml(change.field)}</td><td>${escapeHtml(change.original_value)}</td><td>${escapeHtml(change.revised_value)}</td><td>${escapeHtml(change.status || "Review")}</td></tr>
    `)
  ).join("");

  const reportWindow = window.open("", "_blank");
  if (!reportWindow) {
    alert("Your browser blocked the snapshot window. Allow pop-ups for this site and try again.");
    return;
  }

  const generatedAt = new Date().toLocaleString();
  reportWindow.document.open();
  reportWindow.document.write(`<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TenderIQ Analysis Snapshot</title>
<style>
*{box-sizing:border-box}body{margin:0;padding:34px;color:#1b2b40;font:13px/1.5 Arial,sans-serif;background:#fff}header{border-bottom:3px solid #2f65d5;padding-bottom:18px;margin-bottom:24px}h1{margin:0 0 4px;font-size:27px;color:#172b48}header p,.muted{margin:0;color:#64748b}h2{margin:26px 0 10px;font-size:17px;color:#203957;page-break-after:avoid}table{width:100%;border-collapse:collapse;margin:8px 0 18px}th,td{border:1px solid #dbe3ee;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#edf2f8;color:#243b59;font-weight:700}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.metric{border:1px solid #dbe3ee;border-radius:8px;padding:12px}.metric span{display:block;color:#64748b;font-size:11px}.metric strong{display:block;margin-top:4px;font-size:20px}.tag{display:inline-block;margin-top:4px;padding:2px 6px;border-radius:4px;background:#fff4d6;color:#805b12;font-size:10px;font-weight:700}.note{margin-top:24px;padding:12px;background:#f4f7fb;border-left:3px solid #2f65d5;color:#52647a}.actions{display:flex;gap:10px;margin-bottom:22px}button{border:0;border-radius:6px;padding:10px 16px;color:white;background:#2f65d5;cursor:pointer;font-weight:700}button.secondary{background:#64748b}@media print{body{padding:0}.actions{display:none}h2,tr{break-inside:avoid}@page{size:A4 landscape;margin:12mm}}@media(max-width:650px){body{padding:16px}.metrics{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header><div class="actions"><button onclick="window.print()">Print / Save as PDF</button><button class="secondary" onclick="window.close()">Close</button></div><h1>TenderIQ — Analysis Snapshot</h1><p>Generated: ${escapeHtml(generatedAt)} · Human verification is required before final tender decisions.</p></header>
<h2>Executive Summary</h2><div class="metrics">${summaryHtml}</div>
<h2>Pump Specifications</h2><table><thead><tr><th>Pump</th><th>Parameter</th><th>Extracted value</th><th>Source / location</th></tr></thead><tbody>${pumpHtml || '<tr><td colspan="4">No pump specification records available.</td></tr>'}</tbody></table>
<h2>Bidding Conditions</h2><table><thead><tr><th>Condition</th><th>Category</th><th>Priority</th><th>Source</th></tr></thead><tbody>${conditionHtml || '<tr><td colspan="4">No bidding conditions available.</td></tr>'}</tbody></table>
<h2>Differences explained by a detected revision</h2><table><thead><tr><th>Pump</th><th>Parameter</th><th>Original value</th><th>Revised value</th><th>Revision source</th></tr></thead><tbody>${explainedHtml || '<tr><td colspan="5">No conflict was matched to a detected revision.</td></tr>'}</tbody></table>
<h2>Unresolved Conflicts and Manual Review</h2><table><thead><tr><th>Pump</th><th>Parameter</th><th>Extracted value / details</th><th>Source document(s)</th></tr></thead><tbody>${manualReviewHtml || '<tr><td colspan="4">No unresolved conflict or discrepancy records returned.</td></tr>'}</tbody></table>
<h2>Revision Impact</h2><table><thead><tr><th>Document comparison</th><th>Requirement</th><th>Original</th><th>Revised</th><th>Status</th></tr></thead><tbody>${revisionHtml || '<tr><td colspan="5">No revision comparison details available.</td></tr>'}</tbody></table>
<div class="note">TenderIQ is an extraction and review-support tool. Repeated conditions are retained with their source references. A difference matched to a detected corrigendum is shown separately from unresolved conflicts; this match should still be checked against the source documents. Verify all extracted values before final tender decisions. Missing or ambiguous information must not be treated as confirmed.</div>
</body></html>`);
  reportWindow.document.close();
  reportWindow.focus();
}

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [files, setFiles] = useState([]);
  const [analysis, setAnalysis] = useState(null);

  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");

  const [dragging, setDragging] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [settings, setSettings] = useState(() => {
    const defaults = {
      workspaceName: "Tender Intelligence Workspace",
      defaultReportFormat: "xlsx",
      confirmBeforeClear: true,
    };

    try {
      const saved = JSON.parse(
        window.localStorage.getItem("tenderiq-settings") || "{}"
      );
      return { ...defaults, ...saved };
    } catch {
      return defaults;
    }
  });

  function updateSetting(key, value) {
    setSettings((current) => {
      const updated = { ...current, [key]: value };
      window.localStorage.setItem(
        "tenderiq-settings",
        JSON.stringify(updated)
      );
      return updated;
    });
  }

  function resetSettings() {
    const defaults = {
      workspaceName: "Tender Intelligence Workspace",
      defaultReportFormat: "xlsx",
      confirmBeforeClear: true,
    };
    setSettings(defaults);
    window.localStorage.setItem(
      "tenderiq-settings",
      JSON.stringify(defaults)
    );
    setSuccess("Settings restored to their default values.");
  }

  // BACKEND DATA MAPPING

  const technicalAnalysis = analysis?.technical_analysis || {};
  const biddingAnalysis = analysis?.bidding_analysis || {};
  const procurementAnalysis = analysis?.procurement_analysis || {};
  const procurementLineItems = getArray(procurementAnalysis, "line_items");

  const conflictAnalysis =
    technicalAnalysis.conflict_analysis || {};

  const missingAnalysis =
    technicalAnalysis.missing_requirement_analysis || {};

  const revisionAnalysis =
    analysis?.revision_analysis || {};

  const revisionImpact =
    revisionAnalysis.impact_summary || {};

  const effectiveReview =
    revisionAnalysis.effective_requirement_review || {};

  // Convert pump specifications into table rows.
  const technicalRequirements = useMemo(() => {
    const rows = [];

    const pumps = getArray(
      analysis?.technical_analysis,
      "pumps"
    );

    pumps.forEach((pump) => {
      const specifications = pump.specifications || {};

      Object.entries(specifications).forEach(([field, entries]) => {
        const values = Array.isArray(entries) ? entries : [entries];

        values.forEach((entry) => {
          const record =
            typeof entry === "object" && entry !== null
              ? entry
              : { value: entry };

          rows.push({
            ...record,
            pump_id: pump.pump_id || "Unidentified pump",
            field,
          });
        });
      });
    });

    const unassigned = getArray(
      analysis?.technical_analysis,
      "unassigned_requirements"
    );

    unassigned.forEach((item) => {
      rows.push({
        ...item,
        pump_id: item.pump_id || "Unassigned",
      });
    });

    return rows;
  }, [analysis]);

  const biddingConditions = useMemo(
    () => getArray(biddingAnalysis, "conditions"),
    [analysis]
  );

  const conflicts = useMemo(
    () => getArray(conflictAnalysis, "conflicts"),
    [analysis]
  );

  const potentialDiscrepancies = useMemo(
    () => getArray(
      conflictAnalysis,
      "unresolved_discrepancies"
    ),
    [analysis]
  );

  const missingRequirements = useMemo(
    () => getArray(missingAnalysis, "pump_reports"),
    [analysis]
  );

  const revisionReports = useMemo(
    () => getArray(revisionImpact, "comparisons"),
    [analysis]
  );

  const filteredRequirements = technicalRequirements.filter((item) =>
    JSON.stringify(item).toLowerCase().includes(search.toLowerCase())
  );

  // DASHBOARD COUNTS

  const stats = [
    {
      title: "Documents Uploaded",
      value: analysis?.total_documents ?? files.length,
      icon: FileText,
      color: "blue",
    },
    {
      title: "Technical Requirements",
      value: technicalAnalysis.total_requirements ?? 0,
      icon: ClipboardCheck,
      color: "purple",
    },
    {
      title: "Bidding Conditions",
      value: biddingAnalysis.total_conditions ?? 0,
      icon: Activity,
      color: "green",
    },
    {
      title: "Procurement Line Items",
      value: procurementAnalysis.total_line_items ?? procurementLineItems.length,
      icon: FileSpreadsheet,
      color: "blue",
    },
    {
      title: "Conflicts",
      value:
        (conflictAnalysis.total_conflicts ?? conflicts.length) +
        (conflictAnalysis.total_unresolved_discrepancies ??
          potentialDiscrepancies.length),
      icon: AlertTriangle,
      color: "orange",
    },
  ];

  // FILE HANDLING

  function addFiles(selectedFiles) {
    const selected = Array.from(selectedFiles || []);

    const validFiles = selected.filter((file) => {
      const extension = file.name
        .slice(file.name.lastIndexOf("."))
        .toLowerCase();

      return acceptedExtensions.includes(extension);
    });

    if (validFiles.length !== selected.length) {
      setError(
        "Some files were skipped. Supported formats: PDF, Excel and images."
      );
    } else {
      setError("");
    }

    setFiles((previous) => {
      const existingNames = new Set(
        previous.map((file) => file.name)
      );

      const uniqueFiles = validFiles.filter(
        (file) => !existingNames.has(file.name)
      );

      return [...previous, ...uniqueFiles];
    });

    setAnalysis(null);
    setSuccess("");
  }

  function removeFile(index) {
    setFiles((previous) =>
      previous.filter((_, i) => i !== index)
    );

    setAnalysis(null);
    setSuccess("");
  }

  function clearFiles() {
    if (
      settings.confirmBeforeClear &&
      !window.confirm("Remove all selected tender documents?")
    ) {
      return;
    }

    setFiles([]);
    setAnalysis(null);
    setError("");
    setSuccess("Selected documents cleared.");
  }

  // UPLOAD TENDER PACK

  async function handleUpload() {
    if (!files.length) {
      setError("Please select tender documents first.");
      return;
    }

    setUploading(true);
    setError("");
    setSuccess("");

    try {
      await uploadTenderPack(files);
      setSuccess("Tender pack uploaded successfully.");
    } catch (err) {
      setError(err.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  // ANALYZE TENDER PACK

  async function handleAnalyze() {
    if (!files.length) {
      setError("Please select at least one tender document.");
      setActivePage("Upload Tender");
      return;
    }

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      const result = await analyzeTenderPack(files);

      console.log(
        "TENDERIQ BACKEND RESPONSE:",
        JSON.stringify(result, null, 2)
      );

      const parsedResult =
        typeof result === "string"
          ? JSON.parse(result)
          : result;

      const analysisData =
        parsedResult?.analysis ?? parsedResult;

      if (
        !analysisData ||
        typeof analysisData !== "object" ||
        !analysisData.technical_analysis
      ) {
        console.error(
          "Unexpected TenderIQ response:",
          parsedResult
        );

        throw new Error(
          "The backend response does not contain technical analysis. Check the browser console."
        );
      }

      setAnalysis(analysisData);

      setSuccess("Tender analysis completed successfully.");
      setActivePage("Analysis Overview");
    } catch (err) {
      console.error("TenderIQ analysis error:", err);

      setError(
        err.message || "Analysis failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  // EXPORT REPORTS

  async function handleExport(format) {
    if (!files.length) {
      setError("Please select your tender files before exporting.");
      setActivePage("Upload Tender");
      return;
    }

    setError("");
    setSuccess("");

    try {
      await exportTenderPack(files, format);

      setSuccess(
        `${format.toUpperCase()} report downloaded successfully.`
      );
    } catch (err) {
      setError(err.message || "Report download failed.");
    }
  }

  // PUMP SPECIFICATIONS

  function renderPumpSpecifications() {
    if (!technicalRequirements.length) {
      return (
        <EmptyState text="No pump specifications available. Analyze a tender pack first." />
      );
    }

    return (
      <div className="table-card">
        <div className="table-heading">
          <div>
            <h3>Technical Requirements</h3>
            <p>
              Extracted pump specifications with source information
            </p>
          </div>

          <div className="search-box">
            <Search size={16} />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search requirements..."
            />
          </div>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Pump ID</th>
                <th>Parameter</th>
                <th>Extracted Value</th>
                <th>Source</th>
                <th>Page / Sheet</th>
              </tr>
            </thead>

            <tbody>
              {filteredRequirements.map((item, index) => (
                <tr key={index}>
                  <td>{item.pump_id || "Unassigned"}</td>
                  <td>{item.field || item.parameter || "—"}</td>
                  <td className="value-cell">
                    {formatValue(item.value)}
                  </td>
                  <td>{item.source || "—"}</td>
                  <td>
                    {item.page_number ??
                      item.sheet_name ??
                      "—"}
                  </td>
                </tr>
              ))}

              {filteredRequirements.length === 0 && (
                <tr>
                  <td colSpan="5">
                    No matching requirements found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // PROCUREMENT LINE ITEMS

  function renderProcurementLineItems() {
    if (!procurementLineItems.length) {
      return <EmptyState text="No procurement line items were extracted from this tender. Analyze a tender pack with item-wise purchase schedules to view them here." />;
    }

    return (
      <div className="table-card">
        <div className="table-heading">
          <div>
            <h3>Procurement Line Items</h3>
            <p>Purchase entries, quantities, capacities and delivery locations. A line item does not necessarily represent a unique pump design.</p>
          </div>
        </div>
        <div className="summary-grid">
          <SummaryValue label="Total line items" value={procurementAnalysis.total_line_items ?? procurementLineItems.length} />
          <SummaryValue label="Total quantity" value={procurementAnalysis.total_quantity ?? "Not stated"} />
        </div>
        <div className="table-scroll">
          <table>
            <thead><tr>
              <th>Item Code</th><th>Item Description</th><th>Capacity (m³/hr)</th>
              <th>Quantity</th><th>Delivery Location</th><th>Source</th><th>Page</th>
            </tr></thead>
            <tbody>
              {procurementLineItems.map((item, index) => (
                <tr key={`${item.item_code || "item"}-${index}`}>
                  <td>{formatValue(item.item_code)}</td>
                  <td className="value-cell">{formatValue(item.item_description)}</td>
                  <td>{item.capacity_m3_per_hr == null ? "Not stated" : item.capacity_m3_per_hr}</td>
                  <td>{formatValue(item.quantity_required)}</td>
                  <td>{formatValue(item.delivery_location)}</td>
                  <td>{formatValue(item.source)}</td>
                  <td>{formatValue(item.page_number)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {procurementAnalysis.description && <p className="note">{procurementAnalysis.description}</p>}
      </div>
    );
  }

  // BIDDING CONDITIONS

  function renderBiddingConditions() {
    if (!biddingConditions.length) {
      return (
        <EmptyState text="No bidding conditions found in the analyzed tender pack." />
      );
    }

    return (
      <div className="condition-list">
        {biddingConditions.map((item, index) => (
          <div className="condition-card" key={index}>
            <div className="condition-top">
              <span className="condition-number">
                #{index + 1}
              </span>

              <span
                className={`priority ${
                  String(item.priority || "Needs Review")
                    .toLowerCase()
                    .replace(/\s+/g, "-")
                }`}
              >
                {item.priority || "Needs Review"}
              </span>
            </div>

            <h3>
              {item.condition ||
                item.value ||
                item.description ||
                "Condition"}
            </h3>

            <div className="condition-meta">
              <span>{item.category || "Uncategorized"}</span>
              <span>{item.source || "Source unavailable"}</span>

              {item.page_number && (
                <span>Page {item.page_number}</span>
              )}
            </div>
          </div>
        ))}
      </div>
    );
  }

  // CONFLICTS AND MISSING REQUIREMENTS

  function renderConflictList() {
    function findRevisionMatch(issue) {
      const issuePump = String(issue.pump_id || "").trim().toLowerCase();
      const issueField = String(issue.field || issue.parameter || "")
        .trim()
        .toLowerCase();

      for (const report of revisionReports) {
        for (const change of getArray(report, "changes")) {
          const changeField = String(change.field || "")
            .trim()
            .toLowerCase();

          const pumpText = String(
            change.pump_id || change.pump || change.requirement_id || ""
          ).trim().toLowerCase();

          const sameField = issueField && changeField === issueField;
          const samePump =
            !issuePump ||
            !pumpText ||
            pumpText === issuePump ||
            pumpText.includes(issuePump) ||
            issuePump.includes(pumpText);

          if (
            sameField &&
            samePump &&
            String(change.status || "").toLowerCase() === "changed"
          ) {
            return { report, change };
          }
        }
      }

      return null;
    }

    function getValueEntries(issue) {
      const candidates =
        issue.values ||
        issue.value_groups ||
        issue.conflicting_values ||
        issue.different_values ||
        [];

      if (Array.isArray(candidates)) return candidates;

      if (candidates && typeof candidates === "object") {
        return Object.entries(candidates).map(([value, details]) => ({
          value,
          ...(details && typeof details === "object" ? details : {}),
        }));
      }

      return [];
    }

    function getValueText(entry) {
      if (entry === null || entry === undefined) {
        return "Not stated";
      }

      if (typeof entry !== "object") {
        return formatValue(entry);
      }

      return formatValue(
        entry.value ??
        entry.extracted_value ??
        entry.original_value ??
        entry.display_value ??
        entry.normalized_value
      );
    }

    function getValueSources(entry, issue) {
      if (!entry || typeof entry !== "object") {
        return issue.sources || issue.source_documents || [];
      }

      const sources =
        entry.sources ||
        entry.source_documents ||
        entry.documents ||
        entry.source ||
        [];

      if (Array.isArray(sources)) {
        return sources.map((source) => {
          if (typeof source === "string") return source;

          return [
            source.source || source.filename || source.document || source.name,
            source.page_number ? `Page ${source.page_number}` : "",
            source.sheet_name ? `Sheet ${source.sheet_name}` : "",
          ]
            .filter(Boolean)
            .join(" · ");
        }).filter(Boolean);
      }

      if (typeof sources === "string") return [sources];

      return [];
    }

    const allIssues = [
      ...conflicts.map((item) => ({
        ...item,
        issueType: "Confirmed conflict",
      })),
      ...potentialDiscrepancies.map((item) => ({
        ...item,
        issueType: "Potential discrepancy",
      })),
    ];

    if (!allIssues.length && !missingRequirements.length) {
      return (
        <EmptyState text="No conflict or missing requirement records are available." />
      );
    }

    return (
      <div className="condition-list">
        {allIssues.map((item, index) => {
          const revisionMatch = findRevisionMatch(item);
          const isCorrigendumRevision = Boolean(revisionMatch);
          const valueEntries = getValueEntries(item);

          const originalValue = revisionMatch?.change?.original_value;
          const revisedValue = revisionMatch?.change?.revised_value;

          return (
            <div
              className="condition-card issue-card"
              key={`issue-${index}`}
            >
              <div className="condition-top">
                <span className="issue-label">
                  {isCorrigendumRevision
                    ? "Corrigendum revision"
                    : item.issueType}
                </span>

                <span
                  className={`priority ${
                    isCorrigendumRevision ? "important" : "critical"
                  }`}
                >
                  {isCorrigendumRevision
                    ? "Revision identified"
                    : "Needs manual review"}
                </span>
              </div>

              <h3>
                {item.pump_id ? `${item.pump_id} · ` : ""}
                {item.field || item.parameter || "Requirement discrepancy"}
              </h3>

              {isCorrigendumRevision ? (
                <>
                  <p>
                    This difference is explained by the revision comparison
                    between{" "}
                    {revisionMatch.report.original_document || "the original tender"}
                    {" "}and{" "}
                    {revisionMatch.report.revision_document || "the revised document"}.
                  </p>

                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Original requirement</th>
                          <th>Corrigendum requirement</th>
                          <th>Review status</th>
                        </tr>
                      </thead>

                      <tbody>
                        <tr>
                          <td>{formatValue(originalValue)}</td>
                          <td className="value-cell">
                            {formatValue(revisedValue)}
                          </td>
                          <td>Changed in corrigendum</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </>
              ) : (
                <>
                  <p>
                    {item.message ||
                      item.description ||
                      "Different values were extracted. Verify the source documents before selecting the applicable requirement."}
                  </p>

                  {valueEntries.length > 0 ? (
                    <div className="table-scroll">
                      <table>
                        <thead>
                          <tr>
                            <th>Extracted value</th>
                            <th>Source document(s)</th>
                          </tr>
                        </thead>

                        <tbody>
                          {valueEntries.map((entry, valueIndex) => {
                            const sources = getValueSources(entry, item);

                            return (
                              <tr key={valueIndex}>
                                <td className="value-cell">
                                  {getValueText(entry)}
                                </td>

                                <td>
                                  {sources.length
                                    ? sources.join(", ")
                                    : "Source details unavailable"}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <p className="note">
                      Source-level value details are not available in this
                      analysis record. Check the Pump Specifications page
                      for the extracted values and their source documents.
                    </p>
                  )}
                </>
              )}
            </div>
          );
        })}

        {missingRequirements.map((item, index) => {
          const missingFields = Array.isArray(item.missing_fields)
            ? item.missing_fields
                .map((field) =>
                  typeof field === "object"
                    ? field.label || field.field || field.name
                    : field
                )
                .filter(Boolean)
            : [];

          const foundCount = item.found_count ?? "—";
          const missingCount = item.missing_count ?? missingFields.length;

          return (
            <div
              className="condition-card"
              key={`missing-${index}`}
            >
              <div className="condition-top">
                <span className="issue-label">
                  Specification completeness
                </span>

                <span
                  className={`priority ${
                    Number(missingCount) === 0 ? "important" : "critical"
                  }`}
                >
                  {Number(missingCount) === 0
                    ? "Tracked fields found"
                    : "Missing information"}
                </span>
              </div>

              <h3>{item.pump_id || "Unidentified pump"}</h3>

              <div className="condition-meta">
                <span>Found: {foundCount}</span>
                <span>Missing: {missingCount}</span>
              </div>

              {missingFields.length > 0 ? (
                <>
                  <p>Fields requiring follow-up:</p>
                  <p>{missingFields.join(", ")}</p>
                </>
              ) : Number(missingCount) === 0 ? (
                <p>
                  All tracked pump fields were found in the analyzed documents.
                  This does not guarantee that every possible technical
                  requirement has been specified.
                </p>
              ) : (
                <p>
                  Missing-field details are not available. Review the source
                  documents and the pump specification table.
                </p>
              )}
            </div>
          );
        })}
      </div>
    );
  }

  // REVISION IMPACT

  function renderRevisionImpact() {
    if (!revisionReports.length) {
      return (
        <EmptyState text="No revision comparison is available. Upload an original tender and its corrigendum." />
      );
    }

    return (
      <div className="condition-list">
        {revisionReports.map((report, index) => (
          <div className="condition-card" key={index}>
            <div className="condition-top">
              <span className="condition-number">
                Comparison {index + 1}
              </span>

              <span className="priority important">
                {report.comparison_status || "Review"}
              </span>
            </div>

            <h3>
              {report.original_document || "Original tender"}
            </h3>

            <p>
              Revised document:{" "}
              {report.revision_document || "Not identified"}
            </p>

            <div className="condition-meta">
              <span>Changes: {report.total_changes ?? 0}</span>
              <span>Unchanged: {report.total_unchanged ?? 0}</span>
              <span>Added: {report.total_added ?? 0}</span>
            </div>

            {Array.isArray(report.changes) &&
              report.changes.length > 0 && (
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Requirement</th>
                        <th>Original Value</th>
                        <th>Revised Value</th>
                        <th>Status</th>
                      </tr>
                    </thead>

                    <tbody>
                      {report.changes.map((change, i) => (
                        <tr key={i}>
                          <td>{change.field || "—"}</td>
                          <td>
                            {formatValue(change.original_value)}
                          </td>
                          <td className="value-cell">
                            {formatValue(change.revised_value)}
                          </td>
                          <td>
                            {change.status || "Review required"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
          </div>
        ))}
      </div>
    );
  }

  // ANALYSIS OVERVIEW

 
  function renderOverview() {
    if (!analysis) {
      return (
        <EmptyState text="Your analysis will appear here after processing a tender pack." />
      );
    }

    const totalChanges = revisionReports.reduce(
      (sum, report) => sum + (report.total_changes ?? 0),
      0
    );

    const totalUnchanged = revisionReports.reduce(
      (sum, report) => sum + (report.total_unchanged ?? 0),
      0
    );

    const totalAdded = revisionReports.reduce(
      (sum, report) => sum + (report.total_added ?? 0),
      0
    );

    const manualReviewCount =
      conflicts.length + potentialDiscrepancies.length;

    const revisionChanges = revisionReports.flatMap((report) =>
      (Array.isArray(report.changes) ? report.changes : [])
        .filter((change) =>
          ["changed", "added"].includes(
            String(change.status || "").toLowerCase()
          )
        )
        .map((change) => ({
          ...change,
          revisionDocument: report.revision_document,
        }))
    );

    return (
      <div className="overview-grid">
        <div className="table-card">
          <div className="table-heading">
            <div>
              <h3>Executive Summary</h3>
              <p>
                Overview of the analyzed tender pack and its key findings.
              </p>
            </div>

            <span className="status-success">
              <CheckCircle2 size={15} />
              Analysis completed
            </span>
          </div>

          <div className="summary-grid">
            <SummaryValue
              label="Documents Processed"
              value={analysis.total_documents ?? files.length}
            />

            <SummaryValue
              label="Technical Requirements"
              value={technicalAnalysis.total_requirements ?? 0}
            />

            <SummaryValue
              label="Bidding Conditions"
              value={biddingAnalysis.total_conditions ?? 0}
            />

            <SummaryValue
              label="Identified Pumps"
              value={technicalAnalysis.total_identified_pumps ?? 0}
            />

            <SummaryValue
              label="Confirmed Conflicts"
              value={conflictAnalysis.total_conflicts ?? conflicts.length}
            />

            <SummaryValue
              label="Manual Review Items"
              value={manualReviewCount}
            />
          </div>
        </div>

        <div className="table-card">
          <h3>Revision Impact Summary</h3>
          <p>
            Changes identified between the original tender and its revisions.
          </p>

          <div className="summary-grid">
            <SummaryValue
              label="Comparisons"
              value={revisionReports.length}
            />

            <SummaryValue
              label="Changed"
              value={totalChanges}
            />

            <SummaryValue
              label="Unchanged"
              value={totalUnchanged}
            />

            <SummaryValue
              label="Added"
              value={totalAdded}
            />
          </div>

          {revisionReports.length === 0 && (
            <p className="note">
              No original tender and corrigendum comparison was identified.
            </p>
          )}
        </div>

        <div className="table-card">
          <h3>Important Revision Changes</h3>
          <p>
            Requirements that were changed or added in the revised documents.
          </p>

          {revisionChanges.length > 0 ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Requirement</th>
                    <th>Original Value</th>
                    <th>Revised Value</th>
                    <th>Source</th>
                  </tr>
                </thead>

                <tbody>
                  {revisionChanges.map((change, index) => (
                    <tr key={index}>
                      <td>{change.field || "—"}</td>

                      <td>
                        {formatValue(change.original_value)}
                      </td>

                      <td className="value-cell">
                        {formatValue(change.revised_value)}
                      </td>

                      <td>
                        {change.revisionDocument || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState text="No changed or added revision values were identified." />
          )}
        </div>

        <div className="table-card">
          <h3>Pump Specification Completeness</h3>
          <p>
            Status of the tracked technical fields for each identified pump.
          </p>

          {missingRequirements.length > 0 ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Pump</th>
                    <th>Fields Found</th>
                    <th>Fields Missing</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  {missingRequirements.map((item, index) => (
                    <tr key={index}>
                      <td>{item.pump_id || "Unidentified pump"}</td>

                      <td>{item.found_count ?? "—"}</td>

                      <td>{item.missing_count ?? "—"}</td>

                      <td>
                        {Number(item.missing_count ?? 0) === 0
                          ? "Tracked fields found"
                          : "Needs attention"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState text="No pump completeness reports are available." />
          )}

          <p className="note">
            Completeness is based on the fields tracked by TenderIQ.
            It does not guarantee that every possible technical
            specification has been included.
          </p>
        </div>

        <div className="table-card">
          <h3>Manual Review Required</h3>
          <p>
            Differences that need human verification before finalizing
            tender requirements.
          </p>

          <div className="summary-grid">
            <SummaryValue
              label="Confirmed Conflicts"
              value={conflicts.length}
            />

            <SummaryValue
              label="Potential Discrepancies"
              value={potentialDiscrepancies.length}
            />
          </div>

          {manualReviewCount > 0 ? (
            <p className="note">
              Please review the Conflicts & Missing page for the extracted
              values and their source documents. TenderIQ does not
              automatically select the final applicable value.
            </p>
          ) : (
            <p className="note">
              No conflict or potential discrepancy records were returned
              by the current analysis.
            </p>
          )}
        </div>

        <div className="table-card">
          <h3>Analysis Information</h3>
          <p>Processing and review information.</p>

          <div className="info-row">
            <span>Documents processed</span>
            <strong>{analysis.total_documents ?? files.length}</strong>
          </div>

          <div className="info-row">
            <span>Identified pump groups</span>
            <strong>
              {technicalAnalysis.total_identified_pumps ?? 0}
            </strong>
          </div>

          <div className="info-row">
            <span>Revision comparisons</span>
            <strong>{revisionReports.length}</strong>
          </div>

          <div className="info-row">
            <span>Automatic finalization</span>
            <strong>No</strong>
          </div>

          <p className="note">
            Extracted requirements and revision changes should be
            verified by a human reviewer before making a final
            tender decision.
          </p>
        </div>
      </div>
    );
  }
  // REPORTS

  function renderReports() {
    return (
      <div className="report-grid">
        <div className="report-card">
          <div className="report-icon excel">
            <FileSpreadsheet size={28} />
          </div>

          <h3>Excel Report</h3>
          <p>Download the structured tender analysis workbook.</p>

          <button
            className="primary-button"
            onClick={() => handleExport("xlsx")}
            disabled={!files.length}
          >
            <Download size={17} />
            Download Excel
          </button>
        </div>

        <div className="report-card">
          <div className="report-icon json">
            <FileJson size={28} />
          </div>

          <h3>JSON Report</h3>
          <p>Download machine-readable tender analysis data.</p>

          <button
            className="secondary-button"
            onClick={() => handleExport("json")}
            disabled={!files.length}
          >
            <Download size={17} />
            Download JSON
          </button>
        </div>

        <div className="report-card">
          <div className="report-icon preferred">
            <Download size={28} />
          </div>

          <h3>Preferred Export</h3>
          <p>
            Download the current tender pack using your saved default format
            ({settings.defaultReportFormat.toUpperCase()}).
          </p>

          <button
            className="secondary-button"
            onClick={() => handleExport(settings.defaultReportFormat)}
            disabled={!files.length}
          >
            <Download size={17} />
            Download Preferred Format
          </button>
        </div>

        {analysis && (
          <div className="report-card">
            <div className="report-icon json">
              <FileText size={28} />
            </div>

            <h3>Analysis Snapshot</h3>
            <p>Open a print-ready summary of the current analysis and save it as a PDF.</p>

            <button
              className="secondary-button"
              onClick={() => downloadSnapshot(analysis)}
            >
              <Download size={17} />
              Print / Save Snapshot
            </button>
          </div>
        )}
      </div>
    );
  }

  // SETTINGS

  function renderSettings() {
    return (
      <div className="settings-layout">
        <section className="table-card settings-card">
          <div className="table-heading">
            <div>
              <h3>Workspace preferences</h3>
              <p>Customize the workspace label shown on your dashboard.</p>
            </div>
            <span className="settings-section-icon"><Settings size={19} /></span>
          </div>

          <label className="settings-field">
            <span>Workspace name</span>
            <input
              type="text"
              maxLength={60}
              value={settings.workspaceName}
              onChange={(event) =>
                updateSetting("workspaceName", event.target.value)
              }
              placeholder="Enter workspace name"
            />
            <small>This label appears in the Dashboard workspace heading.</small>
          </label>
        </section>

        <section className="table-card settings-card">
          <div className="table-heading">
            <div>
              <h3>Report preferences</h3>
              <p>Choose the format used by the preferred export action.</p>
            </div>
            <span className="settings-section-icon"><FileSpreadsheet size={19} /></span>
          </div>

          <label className="settings-field">
            <span>Default report format</span>
            <select
              value={settings.defaultReportFormat}
              onChange={(event) =>
                updateSetting("defaultReportFormat", event.target.value)
              }
            >
              <option value="xlsx">Excel workbook (.xlsx)</option>
              <option value="json">JSON data (.json)</option>
            </select>
            <small>You can still download either format from the Reports page.</small>
          </label>
        </section>

        <section className="table-card settings-card">
          <div className="table-heading">
            <div>
              <h3>Document handling</h3>
              <p>Control a confirmation step before clearing selected files.</p>
            </div>
            <span className="settings-section-icon"><ShieldCheck size={19} /></span>
          </div>

          <label className="settings-toggle">
            <span>
              <strong>Confirm before clearing documents</strong>
              <small>Ask before removing all selected files from the upload list.</small>
            </span>
            <input
              type="checkbox"
              checked={settings.confirmBeforeClear}
              onChange={(event) =>
                updateSetting("confirmBeforeClear", event.target.checked)
              }
            />
          </label>

          <div className="settings-info">
            <CheckCircle2 size={17} />
            <span>
              OCR is handled automatically by the backend for supported scanned
              PDFs and uploaded images. No manual OCR switch is required here.
            </span>
          </div>
        </section>

        <section className="table-card settings-card settings-about">
          <div className="table-heading">
            <div>
              <h3>About TenderIQ</h3>
              <p>Project and processing information.</p>
            </div>
            <span className="settings-version">HACKATHON EDITION</span>
          </div>

          <div className="info-row">
            <span>Application</span>
            <strong>TenderIQ</strong>
          </div>
          <div className="info-row">
            <span>Platform</span>
            <strong>AI-assisted tender requirement analyzer</strong>
          </div>
          <div className="info-row">
            <span>Supported documents</span>
            <strong>PDF · XLSX · XLS · PNG · JPG</strong>
          </div>
          <div className="info-row">
            <span>Review policy</span>
            <strong>Human verification required</strong>
          </div>

          <p className="settings-disclaimer">
            TenderIQ supports extraction, comparison and review. It does not
            automatically decide which conflicting or revised tender value is
            legally applicable.
          </p>
        </section>

        <div className="settings-actions">
          <button className="secondary-button" onClick={resetSettings}>
            Restore defaults
          </button>
          <span>Preferences are saved automatically in this browser.</span>
        </div>
      </div>
    );
  }

  // UPLOAD PAGE

  function renderUpload() {
    return (
      <div className="upload-layout">
        <div
          className={`drop-zone ${dragging ? "dragging" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            addFiles(e.dataTransfer.files);
          }}
        >
          <div className="upload-icon">
            <FileUp size={32} />
          </div>

          <h2>Upload your tender documents</h2>

          <p>
            Drag and drop your tender pack here, or browse
            files from your computer.
          </p>

          <label className="primary-button browse-button">
            <FolderOpen size={18} />
            Browse Files

            <input
              type="file"
              multiple
              accept=".pdf,.xlsx,.xls,.png,.jpg,.jpeg"
              onChange={(e) => {
                addFiles(e.target.files);
                e.target.value = "";
              }}
              hidden
            />
          </label>

          <span className="supported-files">
            Supported: PDF, XLSX, XLS, PNG, JPG, JPEG
          </span>
        </div>

        <div className="files-panel">
          <div className="table-heading">
            <div>
              <h3>Selected Documents</h3>
              <p>{files.length} file(s) selected</p>
            </div>

            {files.length > 0 && (
              <button className="text-button" onClick={clearFiles}>
                Clear all
              </button>
            )}
          </div>

          {files.length === 0 ? (
            <EmptyState text="No files selected yet." />
          ) : (
            files.map((file, index) => (
              <div
                className="file-row"
                key={`${file.name}-${index}`}
              >
                <div className="file-type-icon">
                  <FileText size={20} />
                </div>

                <div className="file-details">
                  <strong>{file.name}</strong>
                  <span>
                    {(file.size / 1024 / 1024).toFixed(2)} MB
                  </span>
                </div>

                <button
                  className="icon-button danger"
                  onClick={() => removeFile(index)}
                  title="Remove file"
                >
                  <Trash2 size={17} />
                </button>
              </div>
            ))
          )}

          <div className="upload-actions">
            <button
              className="secondary-button"
              onClick={handleUpload}
              disabled={!files.length || uploading || loading}
            >
              {uploading ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <FileUp size={17} />
              )}

              {uploading ? "Uploading..." : "Upload Pack"}
            </button>

            <button
              className="primary-button"
              onClick={handleAnalyze}
              disabled={!files.length || loading || uploading}
            >
              {loading ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <Activity size={17} />
              )}

              {loading ? "Analyzing..." : "Analyze Tender Pack"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // DASHBOARD

  function renderDashboard() {
    return (
      <>
        <div className="dashboard-intro">
          <div>
            <span className="eyebrow dashboard-eyebrow">
              {settings.workspaceName || "TENDER INTELLIGENCE WORKSPACE"}
            </span>

            <h2>Good to have you here.</h2>

            <p>
              Review pump specifications, commercial
              conditions and tender changes in one place.
            </p>
          </div>

          <button
            className="primary-button"
            onClick={() => setActivePage("Upload Tender")}
          >
            <FileUp size={16} />
            New tender analysis
          </button>
        </div>

        <div className="stats-grid">
          {stats.map((stat) => (
            <button
              className="stat-card"
              key={stat.title}
              onClick={() => {
                const destinations = {
                  "Documents Uploaded": "Upload Tender",
                  "Technical Requirements": "Pump Specifications",
                  "Bidding Conditions": "Bidding Conditions",
                  "Procurement Line Items": "Procurement Line Items",
                  "Conflicts": "Conflicts & Missing",
                };

                setActivePage(
                  destinations[stat.title] || "Analysis Overview"
                );
              }}
            >
              <div className={`stat-icon ${stat.color}`}>
                <stat.icon size={19} />
              </div>

              <div className="stat-copy">
                <span>{stat.title}</span>
                <strong>{stat.value}</strong>
              </div>

              <ArrowUpRight className="stat-arrow" size={16} />
            </button>
          ))}
        </div>

        <div className="dashboard-grid">
          <section className="table-card dashboard-workspace-card">
            <div className="table-heading">
              <div>
                <h3>Analysis workspace</h3>
                <p>
                  Open a section to review extracted tender information
                </p>
              </div>

              <span className="subtle-label">TENDER REVIEW</span>
            </div>

            <div className="workspace-list">
              {navigation.slice(2).map((item) => (
                <button
                  key={item.name}
                  onClick={() => setActivePage(item.name)}
                >
                  <span className="workspace-icon">
                    <item.icon size={17} />
                  </span>

                  <span>{item.name}</span>
                  <ArrowUpRight size={15} />
                </button>
              ))}
            </div>
          </section>

          <section className="table-card quick-card">
            <div className="table-heading">
              <div>
                <h3>Quick actions</h3>
                <p>Continue working with your tender pack</p>
              </div>
            </div>

            <button onClick={() => setActivePage("Upload Tender")}>
              <FileUp size={17} />
              Upload tender documents
              <ArrowUpRight size={15} />
            </button>

            <button
              onClick={handleAnalyze}
              disabled={!files.length || loading}
            >
              {loading ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <Activity size={17} />
              )}

              Run tender analysis
              <ArrowUpRight size={15} />
            </button>

            <button onClick={() => setActivePage("Reports")}>
              <Download size={17} />
              Export analysis reports
              <ArrowUpRight size={15} />
            </button>

            <div className="dashboard-note">
              <div className="dashboard-note-icon">
                <CheckCircle2 size={16} />
              </div>

              <div>
                <strong>Human review stays in control</strong>

                <p>
                  Check extracted values and revision changes
                  before finalizing tender requirements.
                </p>
              </div>
            </div>
          </section>
        </div>

        <section className="table-card dashboard-status-card">
          <div className="table-heading">
            <div>
              <h3>Current tender pack</h3>

              <p>
                {analysis
                  ? "Analysis results are available in your workspace."
                  : "Your selected documents and analysis status will appear here."}
              </p>
            </div>

            <span
              className={`pack-status ${
                analysis ? "complete" : "pending"
              }`}
            >
              <span />
              {analysis ? "Analysis completed" : "Awaiting documents"}
            </span>
          </div>

          <div className="pack-summary-grid">
            <div>
              <span>Selected documents</span>
              <strong>{files.length}</strong>
            </div>

            <div>
              <span>Analysis status</span>
              <strong>
                {analysis ? "Ready to review" : "Not started"}
              </strong>
            </div>

            <div>
              <span>Export formats</span>
              <strong>Excel · JSON</strong>
            </div>
          </div>
        </section>
      </>
    );
  }

  // PAGE ROUTING

  function renderPage() {
    switch (activePage) {
      case "Dashboard":
        return renderDashboard();

      case "Upload Tender":
        return renderUpload();

      case "Analysis Overview":
        return renderOverview();

      case "Pump Specifications":
        return renderPumpSpecifications();

      case "Procurement Line Items":
        return renderProcurementLineItems();

      case "Bidding Conditions":
        return renderBiddingConditions();

      case "Conflicts & Missing":
        return renderConflictList();

      case "Revision Impact":
        return renderRevisionImpact();

      case "Reports":
        return renderReports();

      case "Settings":
        return renderSettings();

      default:
        return renderDashboard();
    }
  }

  // MAIN LAYOUT

  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${
          sidebarOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="brand">
          <div className="brand-logo">
            <Activity size={24} />
          </div>

          <div>
            <h1>
              Tender<span>IQ</span>
            </h1>
            <small>INTELLIGENCE PLATFORM</small>
          </div>

          <button
            className="mobile-close"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map((item) => (
            <button
              key={item.name}
              className={`nav-item ${
                activePage === item.name ? "active" : ""
              }`}
              onClick={() => {
                setActivePage(item.name);
                setSidebarOpen(false);
              }}
            >
              <item.icon size={19} />
              <span>{item.name}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <button
            className={`nav-item ${activePage === "Settings" ? "active" : ""}`}
            onClick={() => {
              setActivePage("Settings");
              setSidebarOpen(false);
              setSuccess("");
            }}
          >
            <Settings size={19} />
            <span>Settings</span>
          </button>

          <div className="sidebar-footer">
            <div className="footer-logo">T</div>

            <div>
              <strong>TenderIQ</strong>
              <span>Hackathon Edition</span>
            </div>
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={21} />
            </button>

            <div>
              <span className="breadcrumb">Workspace /</span>
              <strong>{activePage}</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="api-status">
              <span />
              Backend API
            </div>

            <button
              className="icon-button"
              title="Notifications"
              onClick={() =>
                setSuccess("No new notifications.")
              }
            >
              <Bell size={19} />
            </button>

            <div className="profile-avatar">T</div>
          </div>
        </header>

        <div className="page-content">
          <div className="page-title-row">
            <div>
              <h1>{activePage}</h1>

              <p>
                {activePage === "Dashboard"
                  ? "Your tender analysis workspace at a glance."
                  : `Manage and review ${activePage.toLowerCase()} for your tender pack.`}
              </p>
            </div>

            {analysis && (
              <span className="analysis-badge">
                <CheckCircle2 size={15} />
                Analysis available
              </span>
            )}
          </div>

          {error && (
            <div className="alert alert-error">
              <AlertTriangle size={18} />
              <span>{error}</span>

              <button onClick={() => setError("")}>
                <X size={17} />
              </button>
            </div>
          )}

          {success && (
            <div className="alert alert-success">
              <CheckCircle2 size={18} />
              <span>{success}</span>

              <button onClick={() => setSuccess("")}>
                <X size={17} />
              </button>
            </div>
          )}

          {renderPage()}
        </div>

        <footer className="app-footer">
          <span>
            © 2026 TenderIQ · Tender Intelligence Platform
          </span>

          <span>Built for smarter tender analysis</span>
        </footer>
      </main>
    </div>
  );
}

export default App;