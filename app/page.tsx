"use client";

import { useEffect, useMemo, useState } from "react";

type Invoice = {
  backendId?: string;
  id: string;
  vendor: string;
  initials: string;
  date: string;
  amount: string;
  vat: string;
  status: "Ready for approval" | "Processing" | "Needs attention";
  tone: string;
};

type ApiInvoice = {
  id: string;
  invoice_number: string;
  vendor_name: string;
  invoice_date: string;
  total_amount: number;
  vendor_trn: string | null;
  status: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function mapApiInvoice(invoice: ApiInvoice, index: number): Invoice {
  const statusMap: Record<string, Invoice["status"]> = {
    ready_for_approval: "Ready for approval",
    processing: "Processing",
    needs_attention: "Needs attention",
    posted_to_odoo: "Processing",
    approved: "Processing",
    failed: "Needs attention",
  };
  return {
    backendId: invoice.id,
    id: invoice.invoice_number,
    vendor: invoice.vendor_name,
    initials: invoice.vendor_name.split(" ").map((part) => part[0]).slice(0, 2).join(""),
    date: new Date(invoice.invoice_date).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }),
    amount: new Intl.NumberFormat("en-AE", { style: "currency", currency: "AED" }).format(invoice.total_amount),
    vat: invoice.vendor_trn ? `TRN ··· ${invoice.vendor_trn.slice(-4)}` : "TRN pending",
    status: statusMap[invoice.status] ?? "Processing",
    tone: ["violet", "cyan", "amber", "rose", "green"][index % 5],
  };
}

const invoices: Invoice[] = [
  { id: "INV-2026-1847", vendor: "Emirates Office Supplies", initials: "EO", date: "28 Jul 2026", amount: "AED 14,280.00", vat: "TRN ··· 8173", status: "Ready for approval", tone: "violet" },
  { id: "INV-2026-1846", vendor: "Gulf Cloud Services", initials: "GC", date: "28 Jul 2026", amount: "AED 8,925.00", vat: "TRN ··· 4410", status: "Ready for approval", tone: "cyan" },
  { id: "INV-2026-1845", vendor: "Al Noor Logistics", initials: "AN", date: "27 Jul 2026", amount: "AED 21,440.00", vat: "TRN ··· 9625", status: "Processing", tone: "amber" },
  { id: "INV-2026-1844", vendor: "Vertex Facilities LLC", initials: "VF", date: "27 Jul 2026", amount: "AED 6,615.00", vat: "TRN ··· 2048", status: "Needs attention", tone: "rose" },
  { id: "INV-2026-1843", vendor: "Desert Line Trading", initials: "DL", date: "26 Jul 2026", amount: "AED 11,790.00", vat: "TRN ··· 7356", status: "Ready for approval", tone: "green" },
];

const nav = [
  ["⌂", "Overview"],
  ["▣", "Invoices"],
  ["✓", "Approvals", "4"],
  ["⇄", "Odoo sync"],
  ["◷", "Audit history"],
  ["▥", "Analytics"],
];

export default function Home() {
  const [active, setActive] = useState("Overview");
  const [query, setQuery] = useState("");
  const [showUpload, setShowUpload] = useState(false);
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState<Invoice | null>(null);
  const [invoiceRows, setInvoiceRows] = useState(invoices);
  const [uploading, setUploading] = useState(false);

  async function refreshInvoices() {
    try {
      const response = await fetch(`${API_BASE}/invoices?limit=20`);
      if (!response.ok) return;
      const data: { items: ApiInvoice[] } = await response.json();
      setInvoiceRows(data.items.map(mapApiInvoice));
    } catch {
      // Static demo data keeps the portfolio preview usable without the API.
    }
  }

  useEffect(() => {
    let cancelled = false;
    void fetch(`${API_BASE}/invoices?limit=20`)
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then((data: { items: ApiInvoice[] }) => {
        if (!cancelled) setInvoiceRows(data.items.map(mapApiInvoice));
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(
    () => invoiceRows.filter((i) => `${i.vendor} ${i.id}`.toLowerCase().includes(query.toLowerCase())),
    [invoiceRows, query]
  );

  async function approve(invoice: Invoice) {
    if (invoice.backendId) {
      const response = await fetch(`${API_BASE}/invoices/${invoice.backendId}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approver: "aisha.malik@ledgerops.ai" }),
      });
      if (!response.ok) {
        setNotice("Approval could not be completed — check the audit log");
        return;
      }
      await refreshInvoices();
    }
    setSelected(null);
    setNotice(`${invoice.id} approved and queued for Odoo`);
    window.setTimeout(() => setNotice(""), 3500);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><span>✓</span></div>
          <div><strong>LedgerOps AI</strong><small>Invoice intelligence</small></div>
        </div>
        <nav>
          <p className="nav-label">Workspace</p>
          {nav.map(([icon, label, count]) => (
            <button key={label} className={active === label ? "active" : ""} onClick={() => setActive(label)}>
              <span className="nav-icon">{icon}</span><span>{label}</span>{count && <em>{count}</em>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="odoo-card">
            <div><span className="pulse" /><strong>Odoo connected</strong></div>
            <p>Last sync 2 minutes ago</p>
            <button onClick={() => setNotice("Odoo connection is healthy")}>View connection <span>↗</span></button>
          </div>
          <button className="nav-settings"><span>⚙</span> Settings</button>
          <div className="profile">
            <div className="avatar">AM</div>
            <div><strong>Aisha Malik</strong><small>Finance manager</small></div>
            <span>⋮</span>
          </div>
        </div>
      </aside>

      <section className="content">
        <header>
          <div className="mobile-brand">LedgerOps AI</div>
          <div className="search"><span>⌕</span><input aria-label="Search invoices" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search invoices, vendors..." /><kbd>⌘ K</kbd></div>
          <div className="header-actions">
            <button className="icon-button" aria-label="Notifications">♢<i /></button>
            <button className="upload-button" onClick={() => setShowUpload(true)}><span>＋</span> Upload invoice</button>
          </div>
        </header>

        <div className="page">
          <div className="title-row">
            <div><h1>{active}</h1><p>Here’s what’s happening with your invoices today.</p></div>
            <div className="date-chip">◷ &nbsp; 29 July 2026</div>
          </div>

          <div className="metrics">
            <article>
              <div className="metric-head"><span className="metric-icon purple">▧</span><span className="trend up">↑ 12.5%</span></div>
              <p>Invoices this month</p><h2>248</h2><small>27 processed today</small>
            </article>
            <article>
              <div className="metric-head"><span className="metric-icon orange">◷</span><span className="trend neutral">4 pending</span></div>
              <p>Awaiting approval</p><h2>AED 52,640</h2><small>Across 4 invoices</small>
            </article>
            <article>
              <div className="metric-head"><span className="metric-icon green">✓</span><span className="trend up">↑ 4.2%</span></div>
              <p>Auto-processed</p><h2>94.8%</h2><small>No manual edits needed</small>
            </article>
            <article>
              <div className="metric-head"><span className="metric-icon blue">⇄</span><span className="trend sync">Synced</span></div>
              <p>Posted to Odoo</p><h2>231</h2><small>AED 1.24M this month</small>
            </article>
          </div>

          <div className="main-grid">
            <section className="panel invoice-panel">
              <div className="panel-head">
                <div><h3>Recent invoices</h3><p>Latest documents processed by LedgerOps AI</p></div>
                <button onClick={() => setActive("Invoices")}>View all <span>→</span></button>
              </div>
              <div className="table">
                <div className="tr table-header"><span>Invoice</span><span>Date</span><span>Amount</span><span>Status</span><span /></div>
                {filtered.map((invoice) => (
                  <div className="tr" key={invoice.id}>
                    <div className="vendor-cell"><span className={`vendor-logo ${invoice.tone}`}>{invoice.initials}</span><div><strong>{invoice.vendor}</strong><small>{invoice.id}</small></div></div>
                    <span className="cell-date">{invoice.date}</span>
                    <strong className="amount">{invoice.amount}</strong>
                    <span className={`status ${invoice.status.replaceAll(" ", "-").toLowerCase()}`}><i />{invoice.status}</span>
                    <button className="more" onClick={() => setSelected(invoice)} aria-label={`Open ${invoice.id}`}>•••</button>
                  </div>
                ))}
              </div>
            </section>

            <aside className="panel spend-panel">
              <div className="panel-head">
                <div><h3>Monthly spend</h3><p>July 2026</p></div>
                <button className="dots">•••</button>
              </div>
              <h2>AED 1,284,750</h2>
              <p className="comparison"><span>↑ 8.4%</span> vs. last month</p>
              <div className="chart">
                {[42, 55, 47, 70, 62, 83, 74, 95, 79, 88, 71, 82].map((h, i) => <span key={i} style={{ height: `${h}%` }} className={i === 11 ? "current" : ""} />)}
              </div>
              <div className="chart-labels"><span>Feb</span><span>Mar</span><span>Apr</span><span>May</span><span>Jun</span><span>Jul</span></div>
              <div className="budget"><div><span>Monthly budget</span><strong>AED 1.5M</strong></div><div className="budget-track"><i /></div><small>85.7% used</small></div>
            </aside>
          </div>

          <div className="bottom-grid">
            <section className="panel approval-panel">
              <div className="approval-icon">✓</div>
              <div><h3>4 invoices need your approval</h3><p>AED 52,640 total · Oldest waiting for 6 hours</p></div>
              <div className="stacked-avatars"><span>EO</span><span>GC</span><span>DL</span><span>+1</span></div>
              <button onClick={() => setActive("Approvals")}>Review invoices <span>→</span></button>
            </section>
            <section className="panel health-panel">
              <div><h3>Processing health</h3><p>Last 30 days</p></div>
              <div className="health-stat"><strong>99.2%</strong><span>Success rate</span></div>
              <div className="health-line"><i /></div>
              <div className="health-meta"><span><i className="good" /> 1,842 successful</span><span><i className="bad" /> 15 need attention</span></div>
            </section>
          </div>
        </div>
      </section>

      {showUpload && (
        <div className="modal-backdrop" onMouseDown={() => setShowUpload(false)}>
          <section className="modal" onMouseDown={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowUpload(false)}>×</button>
            <div className="upload-glyph">⇧</div>
            <h2>Upload an invoice</h2>
            <p>Drop a PDF, PNG or JPG. LedgerOps AI will extract fields, validate UAE VAT and check duplicates.</p>
            <label className={`drop-zone ${uploading ? "uploading" : ""}`}>
              <input type="file" accept=".pdf,image/*" onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                void (async () => {
                  setUploading(true);
                  const body = new FormData();
                  body.append("file", file);
                  try {
                    const response = await fetch(`${API_BASE}/invoices/upload`, { method: "POST", body });
                    if (!response.ok) {
                      const error = await response.json().catch(() => ({ detail: "Upload failed" }));
                      throw new Error(error.detail);
                    }
                    await refreshInvoices();
                    setShowUpload(false);
                    setNotice(`${file.name} processed — ready for review`);
                  } catch (error) {
                    setNotice(error instanceof Error ? error.message : "Upload failed");
                  } finally {
                    setUploading(false);
                    window.setTimeout(() => setNotice(""), 4000);
                  }
                })();
              }} />
              <strong>{uploading ? "Extracting invoice…" : "Choose a file"}</strong><span>or drag and drop here · max 15 MB</span>
            </label>
            <div className="pipeline"><span>Extract</span><b>→</b><span>Verify</span><b>→</b><span>Approve</span><b>→</b><span>Odoo</span></div>
          </section>
        </div>
      )}

      {selected && (
        <div className="drawer-backdrop" onMouseDown={() => setSelected(null)}>
          <aside className="drawer" onMouseDown={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setSelected(null)}>×</button>
            <span className={`vendor-logo large ${selected.tone}`}>{selected.initials}</span>
            <h2>{selected.vendor}</h2><p className="drawer-id">{selected.id}</p>
            <div className="checks"><div><span>✓</span><p><strong>Supplier verified</strong><small>Matched to Odoo vendor record</small></p></div><div><span>✓</span><p><strong>UAE VAT valid</strong><small>{selected.vat}</small></p></div><div><span>✓</span><p><strong>No duplicate found</strong><small>Compared against 18,420 records</small></p></div></div>
            <div className="drawer-total"><span>Total amount</span><strong>{selected.amount}</strong></div>
            <button className="approve-button" onClick={() => approve(selected)}>Approve &amp; send to Odoo</button>
          </aside>
        </div>
      )}

      {notice && <div className="toast"><span>✓</span>{notice}</div>}
    </main>
  );
}
