/* Lightweight zero-dependency SVG charts for CloudPDF Studio dashboards */
window.AppCharts = (() => {
  const { esc } = window.AppAPI;

  function columnChart(series, color = "#2563eb") {
    if (!series || !series.length) {
      return `<div class="empty-state">No activity data yet.</div>`;
    }
    const w = 540;
    const h = 190;
    const padL = 32;
    const padR = 14;
    const padT = 16;
    const padB = 34;
    const innerW = w - padL - padR;
    const innerH = h - padT - padB;
    const maxVal = Math.max(1, ...series.map((d) => d.count));
    const slotW = innerW / series.length;
    const barW = Math.min(34, slotW * 0.56);

    const gridLines = [0, 0.5, 1]
      .map((frac) => {
        const y = padT + innerH - frac * innerH;
        const val = Math.round(frac * maxVal);
        return `
          <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="#e2e8f0" stroke-width="1" />
          <text x="${padL - 8}" y="${y + 4}" font-size="10" fill="#94a3b8" text-anchor="end">${val}</text>`;
      })
      .join("");

    const bars = series
      .map((d, i) => {
        const barH = Math.max(2, (d.count / maxVal) * innerH);
        const x = padL + i * slotW + (slotW - barW) / 2;
        const y = padT + innerH - barH;
        return `
          <g>
            <rect x="${x}" y="${y}" width="${barW}" height="${barH}" rx="4" fill="${esc(color)}" opacity="0.9">
              <title>${esc(d.full_date || d.date)}: ${d.count} PDFs</title>
            </rect>
            ${d.count > 0 ? `<text x="${x + barW / 2}" y="${y - 5}" font-size="10" font-weight="700" fill="#334155" text-anchor="middle">${d.count}</text>` : ""}
            <text x="${x + barW / 2}" y="${h - 12}" font-size="10" fill="#64748b" text-anchor="middle">${esc(d.date)}</text>
          </g>`;
      })
      .join("");

    return `<svg viewBox="0 0 ${w} ${h}" style="width:100%; height:auto; display:block;">${gridLines}${bars}</svg>`;
  }

  function horizontalBars(items) {
    if (!items || !items.length) {
      return `<div class="empty-state">Generate PDFs to see template breakdown.</div>`;
    }
    const maxVal = Math.max(1, ...items.map((i) => i.count));
    return `<div style="display:grid; gap:12px;">
      ${items
        .map((item) => {
          const pct = Math.max(4, (item.count / maxVal) * 100);
          return `
            <div>
              <div style="display:flex; justify-content:space-between; font-size:0.82rem; margin-bottom:5px;">
                <span style="font-weight:600; color:#1e293b;">${esc(item.name)}</span>
                <span style="color:#64748b; font-weight:700;">${item.count}</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill" style="width:${pct}%; background:${esc(item.accent || "#2563eb")};"></div>
              </div>
            </div>`;
        })
        .join("")}
    </div>`;
  }

  function statusDonut(counts) {
    const entries = [
      { label: "Completed", value: counts.COMPLETED || 0, color: "#059669" },
      { label: "Queued", value: counts.QUEUED || 0, color: "#d97706" },
      { label: "Processing", value: counts.PROCESSING || 0, color: "#2563eb" },
      { label: "Dead Letter", value: counts.DEAD_LETTER || 0, color: "#dc2626" },
    ];
    const total = entries.reduce((sum, e) => sum + e.value, 0);
    const radius = 58;
    const circ = 2 * Math.PI * radius;
    let offset = 0;

    const slices =
      total === 0
        ? `<circle cx="80" cy="80" r="${radius}" fill="none" stroke="#e2e8f0" stroke-width="20" />`
        : entries
            .filter((e) => e.value > 0)
            .map((e) => {
              const len = (e.value / total) * circ;
              const seg = `<circle cx="80" cy="80" r="${radius}" fill="none" stroke="${e.color}" stroke-width="20"
                stroke-dasharray="${len} ${circ}" stroke-dashoffset="${-offset}" transform="rotate(-90 80 80)" />`;
              offset += len;
              return seg;
            })
            .join("");

    const legend = entries
      .map(
        (e) => `
        <div style="display:flex; align-items:center; justify-content:space-between; font-size:0.83rem;">
          <span style="display:flex; align-items:center; gap:8px;">
            <span style="width:10px; height:10px; border-radius:50%; background:${e.color}; display:inline-block;"></span>
            ${esc(e.label)}
          </span>
          <strong>${e.value}</strong>
        </div>`
      )
      .join("");

    return `
      <div style="display:flex; align-items:center; justify-content:space-around; flex-wrap:wrap; gap:18px;">
        <svg viewBox="0 0 160 160" style="width:160px; height:160px;">
          ${slices}
          <text x="80" y="78" text-anchor="middle" font-size="22" font-weight="800" fill="#0f172a">${total}</text>
          <text x="80" y="96" text-anchor="middle" font-size="10" fill="#64748b">Total Jobs</text>
        </svg>
        <div style="display:grid; gap:10px; min-width:150px;">${legend}</div>
      </div>`;
  }

  return { columnChart, horizontalBars, statusDonut };
})();
