/* CloudPDF Studio — Multi-Dashboard Single Page Application */
(() => {
  const { esc, formatBytes, formatDate, badge, toast, openModal, closeModal, request, copyText } = window.AppAPI;
  const { columnChart, horizontalBars, statusDonut } = window.AppCharts;

  const state = {
    user: null,
    templates: [],
    categories: [],
    currentView: "overview",
    selectedCategory: "All",
    templateSearch: "",
    activeTemplateId: null,
    previewBlobUrl: null,
    studioImageData: "",
    studioJsonMode: false,
    jobsFilter: "ALL",
    jobsScope: "mine",
    jobsAutoTimer: null,
    storageScope: "mine",
  };

  const VIEW_META = {
    overview: ["Overview Dashboard", "Key metrics, recent PDFs, and quick actions"],
    templates: ["Template Studio", "Browse 10 templates, customize fields, and preview PDFs live"],
    jobs: ["Job Queue Dashboard", "Track asynchronous cloud worker jobs, retries, and latency"],
    storage: ["Cloud Storage Vault", "Manage generated PDF objects and HMAC presigned download links"],
    analytics: ["Analytics Dashboard", "Template adoption, throughput trends, and CSV export"],
    admin: ["Admin & Cloud Ops", "Multi-tenant users, worker pool health, and system queue audit"],
    settings: ["API Keys & Profile", "Manage your account details and REST API integration key"],
  };

  const root = document.getElementById("viewRoot");

  function clearTimers() {
    if (state.jobsAutoTimer) {
      clearInterval(state.jobsAutoTimer);
      state.jobsAutoTimer = null;
    }
  }

  function revokePreviewUrl() {
    if (state.previewBlobUrl) {
      URL.revokeObjectURL(state.previewBlobUrl);
      state.previewBlobUrl = null;
    }
  }

  function setHeader(view) {
    const [title, sub] = VIEW_META[view] || VIEW_META.overview;
    document.getElementById("pageTitle").textContent = title;
    document.getElementById("pageSubtitle").textContent = sub;
    document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === view);
    });
  }

  function previewPdfModal(title, url) {
    openModal(
      title,
      `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; gap:8px; flex-wrap:wrap;">
         <span class="mono" style="color:var(--text-muted);">${esc(url.slice(0, 72))}...</span>
         <div style="display:flex; gap:8px;">
           <a class="btn btn-primary btn-sm" href="${esc(url)}&dl=1" download>↓ Download PDF</a>
           <a class="btn btn-secondary btn-sm" href="${esc(url)}" target="_blank" rel="noopener">↗ Open Tab</a>
         </div>
       </div>
       <iframe src="${esc(url)}"></iframe>`
    );
  }

  async function navigate(view, opts = {}) {
    clearTimers();
    state.currentView = view;
    if (opts.templateId) {
      state.activeTemplateId = opts.templateId;
    } else if (view !== "templates") {
      state.activeTemplateId = null;
      revokePreviewUrl();
    }
    setHeader(view);
    root.innerHTML = `<div class="empty-state">Loading dashboard...</div>`;
    try {
      if (view === "overview") await renderOverview();
      else if (view === "templates") await renderTemplatesView();
      else if (view === "jobs") await renderJobsView();
      else if (view === "storage") await renderStorageView();
      else if (view === "analytics") await renderAnalyticsView();
      else if (view === "admin") await renderAdminView();
      else if (view === "settings") await renderSettingsView();
    } catch (err) {
      root.innerHTML = `<div class="form-error">${esc(err.message)}</div>`;
      toast(err.message, "error");
    }
  }

  // -------------------------------------------------------------------
  // 1. Overview Dashboard
  // -------------------------------------------------------------------
  async function renderOverview() {
    const data = await request("/api/dashboard/overview");
    const k = data.kpis;
    const quotaPct = Math.min(100, Math.round((k.storage_bytes / Math.max(1, k.storage_quota_bytes)) * 100));

    const quickTpls = state.templates.slice(0, 4);
    const recentRows = data.recent_jobs
      .map(
        (j) => `
        <tr>
          <td>
            <div style="font-weight:600;">${esc(j.title)}</div>
            <div class="mono" style="color:var(--text-muted); font-size:0.73rem;">${esc(j.job_id)}</div>
          </td>
          <td><span class="badge badge-info">${esc(j.template)}</span></td>
          <td>${badge(j.status)}</td>
          <td>${j.page_count || "—"}</td>
          <td>${j.render_ms ? `${j.render_ms} ms` : "—"}</td>
          <td style="color:var(--text-muted);">${esc(formatDate(j.created_at))}</td>
          <td>
            ${
              j.download_url
                ? `<button class="btn btn-secondary btn-sm js-preview" data-title="${esc(j.title)}" data-url="${esc(j.download_url)}">Preview</button>`
                : `<span style="color:var(--text-soft); font-size:0.78rem;">Pending</span>`
            }
          </td>
        </tr>`
      )
      .join("");

    root.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">PDFs Generated</div>
          <div class="kpi-value">${k.total_pdfs}</div>
          <div class="kpi-sub">${k.total_pages} total pages rendered</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Cloud Storage Used</div>
          <div class="kpi-value">${esc(formatBytes(k.storage_bytes))}</div>
          <div class="progress-track" style="margin-top:8px;">
            <div class="progress-fill" style="width:${quotaPct}%;"></div>
          </div>
          <div class="kpi-sub" style="margin-top:4px;">${quotaPct}% of ${esc(formatBytes(k.storage_quota_bytes))} quota</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Avg Render Latency</div>
          <div class="kpi-value">${k.avg_render_ms} <span style="font-size:1rem; font-weight:600; color:var(--text-muted);">ms</span></div>
          <div class="kpi-sub">Pure-Python vector PDF engine</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Success Rate</div>
          <div class="kpi-value">${k.success_rate}%</div>
          <div class="kpi-sub">${k.queued_jobs} job(s) currently active</div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header">
            <h3>7-Day Generation Activity</h3>
            <span class="badge badge-neutral">Live</span>
          </div>
          <div class="card-body">${columnChart(data.daily_series, "#2563eb")}</div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3>Quick Launch Templates</h3>
            <button class="btn btn-ghost btn-sm" id="ovAllTpls">View all 10 →</button>
          </div>
          <div class="card-body" style="display:grid; gap:10px;">
            ${quickTpls
              .map(
                (t) => `
                <button class="demo-btn js-open-tpl" data-tpl="${esc(t.id)}" style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
                  <div style="display:flex; align-items:center; gap:10px;">
                    <span style="width:10px; height:32px; border-radius:4px; background:${esc(t.accent)}; display:inline-block;"></span>
                    <div>
                      <strong>${esc(t.name)}</strong>
                      <span>${esc(t.category)}</span>
                    </div>
                  </div>
                  <span style="color:var(--primary); font-weight:700; font-size:0.8rem;">Open →</span>
                </button>`
              )
              .join("")}
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>Recent Documents</h3>
          <button class="btn btn-ghost btn-sm" id="ovViewJobs">Open Job Queue →</button>
        </div>
        <div class="table-wrap">
          ${
            recentRows
              ? `<table>
                  <thead><tr><th>Document</th><th>Template</th><th>Status</th><th>Pages</th><th>Render</th><th>Created</th><th>Action</th></tr></thead>
                  <tbody>${recentRows}</tbody>
                 </table>`
              : `<div class="empty-state">No PDFs yet. Click <strong>+ New PDF</strong> to create your first document!</div>`
          }
        </div>
      </div>`;

    document.getElementById("ovAllTpls").addEventListener("click", () => navigate("templates"));
    document.getElementById("ovViewJobs").addEventListener("click", () => navigate("jobs"));
    root.querySelectorAll(".js-open-tpl").forEach((b) =>
      b.addEventListener("click", () => navigate("templates", { templateId: b.dataset.tpl }))
    );
    root.querySelectorAll(".js-preview").forEach((b) =>
      b.addEventListener("click", () => previewPdfModal(b.dataset.title, b.dataset.url))
    );
  }

  // -------------------------------------------------------------------
  // 2. Template Studio Dashboard (Gallery + Live Split-Pane Editor)
  // -------------------------------------------------------------------
  async function renderTemplatesView() {
    if (state.activeTemplateId) {
      const tpl = state.templates.find((t) => t.id === state.activeTemplateId);
      if (tpl) return renderStudioEditor(tpl);
    }

    const categories = ["All", ...state.categories];
    const query = state.templateSearch.toLowerCase();
    const filtered = state.templates.filter((t) => {
      const catOk = state.selectedCategory === "All" || t.category === state.selectedCategory;
      const searchOk =
        !query ||
        t.name.toLowerCase().includes(query) ||
        t.description.toLowerCase().includes(query) ||
        t.category.toLowerCase().includes(query);
      return catOk && searchOk;
    });

    root.innerHTML = `
      <div class="filter-bar">
        <div class="chip-group">
          ${categories
            .map(
              (c) => `<button class="chip ${c === state.selectedCategory ? "active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`
            )
            .join("")}
        </div>
        <input class="form-input" id="tplSearch" type="search" placeholder="Search templates..." value="${esc(state.templateSearch)}" style="max-width:250px;" />
      </div>

      <div class="tpl-grid">
        ${filtered
          .map(
            (t) => `
            <div class="tpl-card">
              <div class="tpl-card-head" style="background:${esc(t.accent)};">
                <span class="badge" style="background:rgba(255,255,255,0.22); color:#fff; width:fit-content;">${esc(t.category)}</span>
                <strong style="font-size:1rem;">${esc(t.name)}</strong>
              </div>
              <div class="tpl-card-body">
                <p>${esc(t.description)}</p>
                <div style="display:flex; justify-content:space-between; align-items:center;">
                  <span class="badge badge-neutral">${esc(t.badge || "Template")}</span>
                  <button class="btn btn-primary btn-sm js-use-tpl" data-tpl="${esc(t.id)}">Customize &amp; Render →</button>
                </div>
              </div>
            </div>`
          )
          .join("") || `<div class="empty-state">No templates match your search.</div>`}
      </div>`;

    root.querySelectorAll(".chip").forEach((chip) =>
      chip.addEventListener("click", () => {
        state.selectedCategory = chip.dataset.cat;
        renderTemplatesView();
      })
    );
    document.getElementById("tplSearch").addEventListener("input", (e) => {
      state.templateSearch = e.target.value;
      renderTemplatesView();
    });
    root.querySelectorAll(".js-use-tpl").forEach((btn) =>
      btn.addEventListener("click", () => {
        state.activeTemplateId = btn.dataset.tpl;
        state.studioImageData = "";
        state.studioJsonMode = false;
        renderTemplatesView();
      })
    );
  }

  function renderStudioEditor(tpl) {
    const sample = { ...tpl.sample_payload };

    const fieldsHtml = tpl.fields
      .map((f) => {
        const val = sample[f.key] ?? "";
        if (f.type === "textarea") {
          return `<div class="form-group">
            <label class="form-label" for="sf_${esc(f.key)}">${esc(f.label)}</label>
            <textarea class="form-textarea" id="sf_${esc(f.key)}" data-key="${esc(f.key)}" rows="3">${esc(val)}</textarea>
          </div>`;
        }
        if (f.type === "select") {
          return `<div class="form-group">
            <label class="form-label" for="sf_${esc(f.key)}">${esc(f.label)}</label>
            <select class="form-select" id="sf_${esc(f.key)}" data-key="${esc(f.key)}">
              ${(f.options || []).map((o) => `<option value="${esc(o)}" ${o === val ? "selected" : ""}>${esc(o)}</option>`).join("")}
            </select>
          </div>`;
        }
        if (f.type === "color") {
          return `<div class="form-group">
            <label class="form-label" for="sf_${esc(f.key)}">${esc(f.label)}</label>
            <input class="form-input" style="height:40px; padding:4px;" id="sf_${esc(f.key)}" data-key="${esc(f.key)}" type="color" value="${esc(val || tpl.accent)}" />
          </div>`;
        }
        if (f.type === "image") {
          return `<div class="form-group">
            <label class="form-label" for="sf_${esc(f.key)}">${esc(f.label)}</label>
            <input class="form-input" id="sf_${esc(f.key)}" type="file" accept="image/png,image/jpeg,image/webp" />
          </div>`;
        }
        return `<div class="form-group">
          <label class="form-label" for="sf_${esc(f.key)}">${esc(f.label)}</label>
          <input class="form-input" id="sf_${esc(f.key)}" data-key="${esc(f.key)}" type="${f.type === "number" ? "number" : "text"}" step="any" value="${esc(val)}" />
        </div>`;
      })
      .join("");

    root.innerHTML = `
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; flex-wrap:wrap; gap:10px;">
        <div style="display:flex; align-items:center; gap:12px;">
          <button class="btn btn-secondary btn-sm" id="studioBackBtn">← All Templates</button>
          <div>
            <strong style="font-size:1.05rem;">${esc(tpl.name)}</strong>
            <span class="badge badge-info" style="margin-left:8px;">${esc(tpl.category)}</span>
          </div>
        </div>
        <button class="btn btn-ghost btn-sm" id="studioToggleJson">${state.studioJsonMode ? "Switch to Form View" : "{ } Edit Raw JSON"}</button>
      </div>

      <div class="studio-layout">
        <div class="card">
          <div class="card-header">
            <h3>Document Content</h3>
            <button class="btn btn-ghost btn-sm" id="studioResetBtn">Reset Sample</button>
          </div>
          <div class="card-body">
            <div id="studioFormArea" style="display:${state.studioJsonMode ? "none" : "block"};">
              ${fieldsHtml}
            </div>
            <div id="studioJsonArea" style="display:${state.studioJsonMode ? "block" : "none"};">
              <div class="form-group">
                <label class="form-label">Payload JSON</label>
                <textarea class="form-textarea mono" id="studioJsonInput" rows="18">${esc(JSON.stringify(sample, null, 2))}</textarea>
              </div>
            </div>
            <div class="studio-actions">
              <button class="btn btn-secondary" id="studioPreviewBtn">⟳ Update Preview</button>
              <button class="btn btn-primary" id="studioQueueBtn">☁ Queue Async Job</button>
              <button class="btn btn-success" id="studioDownloadBtn">↓ Generate &amp; Download</button>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <h3>Live PDF Preview</h3>
            <span class="badge badge-neutral" id="previewStatus">Loading...</span>
          </div>
          <iframe class="studio-preview-frame" id="studioPreviewFrame" title="Live PDF Preview"></iframe>
        </div>
      </div>`;

    const collectPayload = () => {
      if (state.studioJsonMode) {
        return JSON.parse(document.getElementById("studioJsonInput").value);
      }
      const payload = {};
      root.querySelectorAll("#studioFormArea [data-key]").forEach((el) => {
        const key = el.dataset.key;
        payload[key] = el.type === "number" ? Number(el.value || 0) : el.value;
      });
      if (state.studioImageData) payload.image = state.studioImageData;
      return payload;
    };

    const imageInput = document.getElementById("sf_image");
    if (imageInput) {
      imageInput.addEventListener("change", (e) => {
        const file = e.target.files?.[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = () => {
          state.studioImageData = String(reader.result || "");
          toast("Image attached for PDF render", "success");
          refreshPreview();
        };
        reader.readAsDataURL(file);
      });
    }

    const refreshPreview = async () => {
      const statusEl = document.getElementById("previewStatus");
      statusEl.textContent = "Rendering...";
      try {
        const payload = collectPayload();
        const res = await request(`/api/templates/${tpl.id}/preview`, {
          method: "POST",
          body: { payload },
        });
        const blob = await res.blob();
        revokePreviewUrl();
        state.previewBlobUrl = URL.createObjectURL(blob);
        document.getElementById("studioPreviewFrame").src = state.previewBlobUrl;
        const pages = res.headers.get("X-Page-Count") || "1";
        statusEl.textContent = `${pages} page(s) · ${formatBytes(blob.size)}`;
      } catch (err) {
        statusEl.textContent = "Error";
        toast(err.message, "error");
      }
    };

    document.getElementById("studioBackBtn").addEventListener("click", () => {
      state.activeTemplateId = null;
      revokePreviewUrl();
      renderTemplatesView();
    });
    document.getElementById("studioToggleJson").addEventListener("click", () => {
      try {
        if (!state.studioJsonMode) {
          document.getElementById("studioJsonInput").value = JSON.stringify(collectPayload(), null, 2);
        }
        state.studioJsonMode = !state.studioJsonMode;
        document.getElementById("studioFormArea").style.display = state.studioJsonMode ? "none" : "block";
        document.getElementById("studioJsonArea").style.display = state.studioJsonMode ? "block" : "none";
        document.getElementById("studioToggleJson").textContent = state.studioJsonMode ? "Switch to Form View" : "{ } Edit Raw JSON";
      } catch (err) {
        toast("Fix invalid JSON first", "error");
      }
    });
    document.getElementById("studioResetBtn").addEventListener("click", () => renderStudioEditor(tpl));
    document.getElementById("studioPreviewBtn").addEventListener("click", refreshPreview);

    document.getElementById("studioQueueBtn").addEventListener("click", async () => {
      try {
        const payload = collectPayload();
        const data = await request("/api/jobs", {
          method: "POST",
          body: { template: tpl.id, payload, priority: 5 },
        });
        toast(`Queued async job ${data.job.job_id}`, "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });

    document.getElementById("studioDownloadBtn").addEventListener("click", async () => {
      try {
        const payload = collectPayload();
        const res = await request("/api/pdf/render", {
          method: "POST",
          body: { template: tpl.id, payload },
        });
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${tpl.id}-${Date.now()}.pdf`;
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 4000);
        toast(`PDF saved to Cloud Vault (${res.headers.get("X-Render-Ms")} ms)`, "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });

    refreshPreview();
  }

  // -------------------------------------------------------------------
  // 3. Job Queue Dashboard
  // -------------------------------------------------------------------
  async function renderJobsView() {
    const scopeParam = state.user?.role === "admin" ? state.jobsScope : "mine";
    const data = await request(`/api/jobs?status=${encodeURIComponent(state.jobsFilter)}&scope=${scopeParam}&limit=60`);
    const c = data.counts;

    const rows = data.jobs
      .map(
        (j) => `
        <tr>
          <td>
            <div style="font-weight:600;">${esc(j.title)}</div>
            <div class="mono" style="color:var(--text-muted); font-size:0.72rem;">${esc(j.job_id)}${j.user_email && scopeParam === "all" ? ` · ${esc(j.user_email)}` : ""}</div>
          </td>
          <td><span class="badge badge-info">${esc(j.template)}</span></td>
          <td><span class="badge badge-neutral">${esc(j.mode)}</span></td>
          <td>${badge(j.status)}</td>
          <td>${j.attempts}/${j.max_retries}</td>
          <td>${j.size_bytes ? esc(formatBytes(j.size_bytes)) : "—"}</td>
          <td>${j.render_ms ? `${j.render_ms} ms` : "—"}</td>
          <td>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              ${j.download_url ? `<button class="btn btn-secondary btn-sm js-preview" data-title="${esc(j.title)}" data-url="${esc(j.download_url)}">PDF</button>` : ""}
              <button class="btn btn-ghost btn-sm js-inspect" data-id="${esc(j.job_id)}">Inspect</button>
              ${["FAILED", "DEAD_LETTER"].includes(j.status) ? `<button class="btn btn-primary btn-sm js-retry" data-id="${esc(j.job_id)}">Retry</button>` : ""}
              <button class="btn btn-danger btn-sm js-del-job" data-id="${esc(j.job_id)}">✕</button>
            </div>
          </td>
        </tr>`
      )
      .join("");

    root.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Completed</div><div class="kpi-value" style="color:var(--success);">${c.COMPLETED || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Queued</div><div class="kpi-value" style="color:var(--warning);">${c.QUEUED || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Processing</div><div class="kpi-value" style="color:var(--primary);">${c.PROCESSING || 0}</div></div>
        <div class="kpi-card"><div class="kpi-label">Dead Letter</div><div class="kpi-value" style="color:var(--danger);">${c.DEAD_LETTER || 0}</div></div>
      </div>

      <div class="filter-bar">
        <div class="chip-group">
          ${["ALL", "COMPLETED", "QUEUED", "PROCESSING", "DEAD_LETTER"]
            .map((s) => `<button class="chip ${s === state.jobsFilter ? "active" : ""}" data-status="${s}">${s}</button>`)
            .join("")}
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          ${
            state.user?.role === "admin"
              ? `<select class="form-select" id="jobsScopeSel" style="width:auto;">
                   <option value="mine" ${state.jobsScope === "mine" ? "selected" : ""}>My Jobs</option>
                   <option value="all" ${state.jobsScope === "all" ? "selected" : ""}>All Users (Admin)</option>
                 </select>`
              : ""
          }
          <button class="btn btn-secondary btn-sm" id="jobsRefreshBtn">↻ Refresh</button>
        </div>
      </div>

      <div class="card">
        <div class="table-wrap">
          ${
            rows
              ? `<table>
                   <thead><tr><th>Job</th><th>Template</th><th>Mode</th><th>Status</th><th>Attempts</th><th>Size</th><th>Latency</th><th>Actions</th></tr></thead>
                   <tbody>${rows}</tbody>
                 </table>`
              : `<div class="empty-state">No jobs match the selected filter.</div>`
          }
        </div>
      </div>`;

    root.querySelectorAll(".chip[data-status]").forEach((b) =>
      b.addEventListener("click", () => {
        state.jobsFilter = b.dataset.status;
        renderJobsView();
      })
    );
    const scopeSel = document.getElementById("jobsScopeSel");
    if (scopeSel) {
      scopeSel.addEventListener("change", (e) => {
        state.jobsScope = e.target.value;
        renderJobsView();
      });
    }
    document.getElementById("jobsRefreshBtn").addEventListener("click", () => renderJobsView());
    root.querySelectorAll(".js-preview").forEach((b) =>
      b.addEventListener("click", () => previewPdfModal(b.dataset.title, b.dataset.url))
    );
    root.querySelectorAll(".js-inspect").forEach((b) =>
      b.addEventListener("click", async () => {
        const res = await request(`/api/jobs/${b.dataset.id}`);
        openModal(
          `Job Details · ${b.dataset.id}`,
          `<pre class="code-block">${esc(JSON.stringify(res.job, null, 2))}</pre>`
        );
      })
    );
    root.querySelectorAll(".js-retry").forEach((b) =>
      b.addEventListener("click", async () => {
        await request(`/api/jobs/${b.dataset.id}/retry`, { method: "POST" });
        toast("Job re-queued for worker pool", "success");
        renderJobsView();
      })
    );
    root.querySelectorAll(".js-del-job").forEach((b) =>
      b.addEventListener("click", async () => {
        await request(`/api/jobs/${b.dataset.id}`, { method: "DELETE" });
        toast("Job and artifact deleted", "info");
        renderJobsView();
      })
    );

    if ((c.QUEUED || 0) + (c.PROCESSING || 0) > 0) {
      state.jobsAutoTimer = setInterval(() => {
        if (state.currentView === "jobs") renderJobsView();
      }, 2500);
    }
  }

  // -------------------------------------------------------------------
  // 4. Cloud Storage Vault Dashboard
  // -------------------------------------------------------------------
  async function renderStorageView() {
    const scopeParam = state.user?.role === "admin" ? state.storageScope : "mine";
    const data = await request(`/api/storage/objects?scope=${scopeParam}`);

    const rows = data.objects
      .map(
        (obj) => `
        <tr>
          <td>
            <div style="font-weight:600;">${esc(obj.title)}</div>
            <div class="mono" style="color:var(--text-muted); font-size:0.72rem;">${esc(obj.key)}</div>
          </td>
          <td><span class="badge badge-info">${esc(obj.template)}</span></td>
          <td>${esc(formatBytes(obj.size_bytes))}</td>
          <td class="mono" style="color:var(--text-muted);">${esc(obj.etag.slice(0, 12))}…</td>
          <td style="color:var(--text-muted);">${esc(formatDate(obj.created_at))}</td>
          <td>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-secondary btn-sm js-preview" data-title="${esc(obj.title)}" data-url="${esc(obj.download_url)}">Preview</button>
              <button class="btn btn-primary btn-sm js-presign" data-key="${esc(obj.key)}">Presign Link</button>
              <a class="btn btn-ghost btn-sm" href="${esc(obj.download_url)}&dl=1" download>↓</a>
              <button class="btn btn-danger btn-sm js-del-obj" data-key="${esc(obj.key)}">✕</button>
            </div>
          </td>
        </tr>`
      )
      .join("");

    root.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Object Bucket</div><div class="kpi-value mono" style="font-size:1.15rem;">${esc(data.bucket)}</div><div class="kpi-sub">HMAC-SHA256 signed downloads</div></div>
        <div class="kpi-card"><div class="kpi-label">Stored Artifacts</div><div class="kpi-value">${data.objects.length}</div><div class="kpi-sub">PDF documents in vault</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Vault Size</div><div class="kpi-value">${esc(formatBytes(data.total_bytes))}</div><div class="kpi-sub">SHA-256 verified integrity</div></div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>Stored PDF Objects</h3>
          ${
            state.user?.role === "admin"
              ? `<select class="form-select" id="storageScopeSel" style="width:auto;">
                   <option value="mine" ${state.storageScope === "mine" ? "selected" : ""}>My Bucket Prefix</option>
                   <option value="all" ${state.storageScope === "all" ? "selected" : ""}>All Tenant Objects</option>
                 </select>`
              : `<span class="badge badge-neutral">Private Prefix</span>`
          }
        </div>
        <div class="table-wrap">
          ${
            rows
              ? `<table>
                   <thead><tr><th>Object</th><th>Template</th><th>Size</th><th>SHA-256 ETag</th><th>Uploaded</th><th>Actions</th></tr></thead>
                   <tbody>${rows}</tbody>
                 </table>`
              : `<div class="empty-state">Your Cloud Storage Vault is empty.</div>`
          }
        </div>
      </div>`;

    const sel = document.getElementById("storageScopeSel");
    if (sel) {
      sel.addEventListener("change", (e) => {
        state.storageScope = e.target.value;
        renderStorageView();
      });
    }
    root.querySelectorAll(".js-preview").forEach((b) =>
      b.addEventListener("click", () => previewPdfModal(b.dataset.title, b.dataset.url))
    );
    root.querySelectorAll(".js-presign").forEach((b) =>
      b.addEventListener("click", async () => {
        const res = await request("/api/storage/presign", {
          method: "POST",
          body: { key: b.dataset.key, ttl_seconds: 900 },
        });
        const fullUrl = `${window.location.origin}${res.url}`;
        openModal(
          "HMAC Presigned Download URL",
          `<p style="font-size:0.86rem; color:var(--text-muted); margin-bottom:12px;">
             This temporary signed link grants read access to the PDF for <strong>15 minutes</strong> without requiring login.
           </p>
           <div class="code-block" style="word-break:break-all;">${esc(fullUrl)}</div>
           <div style="display:flex; gap:8px; margin-top:14px;">
             <button class="btn btn-primary btn-sm" id="copySignedBtn">Copy Link</button>
             <a class="btn btn-secondary btn-sm" href="${esc(fullUrl)}" target="_blank" rel="noopener">Open PDF</a>
           </div>`
        );
        document.getElementById("copySignedBtn").addEventListener("click", () => copyText(fullUrl, "Presigned URL copied!"));
      })
    );
    root.querySelectorAll(".js-del-obj").forEach((b) =>
      b.addEventListener("click", async () => {
        await request(`/api/storage/objects?key=${encodeURIComponent(b.dataset.key)}`, { method: "DELETE" });
        toast("Object deleted from storage", "info");
        renderStorageView();
      })
    );
  }

  // -------------------------------------------------------------------
  // 5. Analytics Dashboard
  // -------------------------------------------------------------------
  async function renderAnalyticsView() {
    const data = await request("/api/dashboard/analytics");
    const s = data.summary;

    root.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:10px;">
        <div>
          <span class="badge badge-info">Scope: ${esc(data.scope.toUpperCase())}</span>
        </div>
        <a class="btn btn-secondary btn-sm" href="/api/dashboard/analytics/export" download>↓ Export Usage CSV</a>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total Jobs</div><div class="kpi-value">${s.total_jobs}</div><div class="kpi-sub">${s.completed_jobs} completed</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Pages</div><div class="kpi-value">${s.total_pages}</div><div class="kpi-sub">${esc(formatBytes(s.total_bytes))} generated</div></div>
        <div class="kpi-card"><div class="kpi-label">Avg Render Time</div><div class="kpi-value">${s.avg_render_ms} ms</div><div class="kpi-sub">Mean worker latency</div></div>
        <div class="kpi-card"><div class="kpi-label">Peak Render Time</div><div class="kpi-value">${s.peak_render_ms} ms</div><div class="kpi-sub">Max recorded job</div></div>
      </div>

      <div class="grid-even">
        <div class="card">
          <div class="card-header"><h3>Usage by Template</h3></div>
          <div class="card-body">${horizontalBars(data.by_template)}</div>
        </div>
        <div class="card">
          <div class="card-header"><h3>Job Status Distribution</h3></div>
          <div class="card-body">${statusDonut(data.status_counts)}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h3>10-Day Throughput Trend</h3></div>
        <div class="card-body">${columnChart(data.daily_series, "#4f46e5")}</div>
      </div>`;
  }

  // -------------------------------------------------------------------
  // 6. Admin & Cloud Ops Dashboard
  // -------------------------------------------------------------------
  async function renderAdminView() {
    const data = await request("/api/dashboard/admin");
    const w = data.workers;

    const userRows = data.users
      .map(
        (u) => `
        <tr>
          <td>
            <div style="font-weight:600;">${esc(u.name)}</div>
            <div class="mono" style="color:var(--text-muted); font-size:0.72rem;">${esc(u.email)}</div>
          </td>
          <td><span class="badge ${u.role === "admin" ? "badge-info" : "badge-neutral"}">${esc(u.role)}</span></td>
          <td>${esc(u.plan)}</td>
          <td>${u.total_jobs} (${u.completed_jobs || 0} ok)</td>
          <td>${esc(formatBytes(u.total_bytes))}</td>
          <td>${u.is_active ? badge("active") : badge("failed")}</td>
          <td>
            ${
              u.id !== state.user.id
                ? `<button class="btn btn-secondary btn-sm js-toggle-user" data-id="${esc(u.id)}">${u.is_active ? "Suspend" : "Activate"}</button>`
                : `<span style="color:var(--text-soft); font-size:0.76rem;">Current</span>`
            }
          </td>
        </tr>`
      )
      .join("");

    const jobRows = data.recent_jobs
      .map(
        (j) => `
        <tr>
          <td class="mono">${esc(j.job_id)}</td>
          <td>${esc(j.user_email || j.user_id)}</td>
          <td><span class="badge badge-info">${esc(j.template)}</span></td>
          <td>${badge(j.status)}</td>
          <td>${j.render_ms ? `${j.render_ms} ms` : "—"}</td>
          <td style="color:var(--text-muted);">${esc(formatDate(j.created_at))}</td>
        </tr>`
      )
      .join("");

    root.innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Worker Pool</div>
          <div class="kpi-value">${w.active_workers}/${w.configured_concurrency}</div>
          <div class="kpi-sub">${badge(w.status)} · ${w.processed_this_session} rendered</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Registered Tenants</div>
          <div class="kpi-value">${data.system.total_users}</div>
          <div class="kpi-sub">${data.system.active_users} active accounts</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Cluster Storage</div>
          <div class="kpi-value">${esc(formatBytes(data.storage.total_bytes))}</div>
          <div class="kpi-sub">${data.storage.object_count} total PDF objects</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Queue Depth / DLQ</div>
          <div class="kpi-value">${data.queue_counts.QUEUED || 0} / ${data.queue_counts.DEAD_LETTER || 0}</div>
          <div class="kpi-sub">Max retries: ${data.system.max_retries}</div>
        </div>
      </div>

      <div class="card" style="margin-bottom:20px;">
        <div class="card-header"><h3>Multi-Tenant Users</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>User</th><th>Role</th><th>Plan</th><th>Jobs</th><th>Storage</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>${userRows}</tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h3>Global Job Audit Feed</h3></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Job ID</th><th>Tenant</th><th>Template</th><th>Status</th><th>Latency</th><th>Timestamp</th></tr></thead>
            <tbody>${jobRows}</tbody>
          </table>
        </div>
      </div>`;

    root.querySelectorAll(".js-toggle-user").forEach((b) =>
      b.addEventListener("click", async () => {
        await request(`/api/dashboard/admin/users/${b.dataset.id}/toggle`, { method: "POST" });
        toast("User account status updated", "success");
        renderAdminView();
      })
    );
  }

  // -------------------------------------------------------------------
  // 7. API Keys & Profile Settings
  // -------------------------------------------------------------------
  async function renderSettingsView() {
    const me = await request("/api/auth/me");
    state.user = me.user;
    const u = state.user;
    const origin = window.location.origin;

    root.innerHTML = `
      <div class="grid-even">
        <div class="card">
          <div class="card-header"><h3>Account Profile</h3></div>
          <div class="card-body">
            <div class="form-group"><label class="form-label">Full Name</label><div class="form-input" style="background:var(--surface-alt);">${esc(u.name)}</div></div>
            <div class="form-group"><label class="form-label">Email Address</label><div class="form-input" style="background:var(--surface-alt);">${esc(u.email)}</div></div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">Role</label><div class="form-input" style="background:var(--surface-alt); text-transform:uppercase;">${esc(u.role)}</div></div>
              <div class="form-group"><label class="form-label">Plan Tier</label><div class="form-input" style="background:var(--surface-alt);">${esc(u.plan)} (${u.rpm_limit} RPM)</div></div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><h3>REST API Key</h3></div>
          <div class="card-body">
            <p style="font-size:0.84rem; color:var(--text-muted); margin-bottom:12px;">
              Authenticate external apps or scripts using the <code>X-API-Key</code> header.
            </p>
            <div class="code-block" id="apiKeyDisplay">${esc(u.api_key)}</div>
            <div style="display:flex; gap:8px; margin-top:12px; flex-wrap:wrap;">
              <button class="btn btn-primary btn-sm" id="copyApiKeyBtn">Copy API Key</button>
              <button class="btn btn-danger btn-sm" id="regenApiKeyBtn">Regenerate Key</button>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><h3>Quick cURL Integration Snippet</h3></div>
        <div class="card-body">
          <pre class="code-block">curl -X POST ${esc(origin)}/api/pdf/render \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: ${esc(u.api_key)}" \\
  -d '{"template": "certificate", "payload": {"recipient": "${esc(u.name)}", "course": "Cloud Systems"}}' \\
  --output certificate.pdf</pre>
        </div>
      </div>`;

    document.getElementById("copyApiKeyBtn").addEventListener("click", () => copyText(u.api_key, "API key copied!"));
    document.getElementById("regenApiKeyBtn").addEventListener("click", async () => {
      const res = await request("/api/auth/api-key/regenerate", { method: "POST" });
      state.user.api_key = res.api_key;
      toast("New API key generated", "success");
      renderSettingsView();
    });
  }

  // -------------------------------------------------------------------
  // Bootstrap
  // -------------------------------------------------------------------
  async function boot() {
    document.getElementById("modalCloseBtn").addEventListener("click", closeModal);
    document.getElementById("appModal").addEventListener("click", (e) => {
      if (e.target.id === "appModal") closeModal();
    });
    document.querySelectorAll(".nav-item[data-view]").forEach((btn) =>
      btn.addEventListener("click", () => navigate(btn.dataset.view))
    );
    document.getElementById("globalRefreshBtn").addEventListener("click", () => navigate(state.currentView));
    document.getElementById("quickNewBtn").addEventListener("click", () => navigate("templates"));
    document.getElementById("logoutBtn").addEventListener("click", async () => {
      await request("/api/auth/logout", { method: "POST" });
      window.location.href = "/login";
    });

    const [meRes, tplRes] = await Promise.all([request("/api/auth/me"), request("/api/templates")]);
    state.user = meRes.user;
    state.templates = tplRes.templates;
    state.categories = tplRes.categories;

    document.getElementById("sidebarUserName").textContent = state.user.name;
    document.getElementById("sidebarUserPlan").textContent = `${state.user.plan} · ${state.user.role.toUpperCase()}`;
    document.getElementById("userAvatar").textContent = (state.user.name || "U")[0].toUpperCase();

    if (state.user.role === "admin") {
      document.getElementById("adminNavLabel").style.display = "block";
      document.getElementById("adminNavBtn").style.display = "flex";
    }

    await navigate("overview");
  }

  boot().catch((err) => {
    console.error(err);
    root.innerHTML = `<div class="form-error">Failed to initialize app: ${esc(err.message)}</div>`;
  });
})();
