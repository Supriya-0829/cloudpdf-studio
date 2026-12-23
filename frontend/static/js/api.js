/* CloudPDF Studio — API Client & UI Utilities */
window.AppAPI = (() => {
  function esc(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatBytes(bytes) {
    const n = Number(bytes) || 0;
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    return `${(n / (1024 * 1024)).toFixed(2)} MB`;
  }

  function formatDate(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso).slice(0, 16);
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function badge(status) {
    const key = String(status || "neutral").toLowerCase();
    return `<span class="badge badge-${esc(key)}">${esc(status)}</span>`;
  }

  function toast(message, type = "info") {
    const box = document.getElementById("toastContainer");
    if (!box) return;
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    box.appendChild(el);
    setTimeout(() => el.remove(), 3400);
  }

  function openModal(title, htmlContent) {
    document.getElementById("modalTitle").textContent = title;
    document.getElementById("modalBody").innerHTML = htmlContent;
    document.getElementById("appModal").classList.add("open");
  }

  function closeModal() {
    document.getElementById("appModal").classList.remove("open");
    document.getElementById("modalBody").innerHTML = "";
  }

  async function request(path, options = {}) {
    const opts = {
      headers: { ...(options.headers || {}) },
      ...options,
    };
    if (opts.body && typeof opts.body === "object" && !(opts.body instanceof FormData)) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    const res = await fetch(path, opts);
    if (res.status === 401 && !path.includes("/api/auth/")) {
      window.location.href = "/login";
      throw new Error("Session expired");
    }
    const ct = res.headers.get("content-type") || "";
    if (!res.ok) {
      let msg = `Request failed (${res.status})`;
      if (ct.includes("application/json")) {
        const errData = await res.json();
        msg = errData.error || msg;
      }
      throw new Error(msg);
    }
    if (ct.includes("application/json")) return res.json();
    return res;
  }

  async function copyText(text, label = "Copied to clipboard") {
    try {
      await navigator.clipboard.writeText(text);
      toast(label, "success");
    } catch {
      toast("Unable to copy automatically", "error");
    }
  }

  return { esc, formatBytes, formatDate, badge, toast, openModal, closeModal, request, copyText };
})();
