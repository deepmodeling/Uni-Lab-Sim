"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const show = (ok, text) => { const n = $("factoryResult"); n.className = `result-box ${ok ? "success" : "error"}`; n.textContent = text; };
  const render = data => {
    const nodes = Array.isArray(data.nodes) ? data.nodes : [];
    const stats = data.stats || data.evidence || {};
    $("factorySummary").textContent = '变量 ' + (stats.nodes ?? nodes.length)
      + ' · 不支持 ' + (stats.unsupported ?? 0) + ' · 重复 ' + (stats.duplicates ?? 0);
    const groups = new Map();
    for (const n of nodes) {
      const name = n.device_group || n.device_path || n.device_id;
      if (!groups.has(name)) groups.set(name, {actions: 0, states: 0});
      groups.get(name)[n.role === "action" ? "actions" : "states"]++;
    }
    const box = $("factoryDevices");
    box.replaceChildren();
    for (const [name, counts] of groups) {
      const row = document.createElement("div");
      row.className = "object-row";
      const label = document.createElement("strong");
      label.textContent = name;
      const summary = document.createElement("span");
      summary.textContent = "动作 " + counts.actions + " · 状态 " + counts.states;
      row.append(label, summary);
      box.append(row);
    }
    if (!groups.size) box.textContent = "暂无设备";
  };
  async function post(url, body) { const r = await fetch(url, {method:"POST", headers:{"content-type":"application/json"}, body:JSON.stringify(body)}); const d = await r.json(); if (!r.ok) throw new Error(d.detail || "请求失败"); return d; }
  async function ensureUpload() {
    const file = $("factoryFile")?.files?.[0];
    if (!file) throw new Error("请先选择 CSV 文件");
    const bytes = new Uint8Array(await file.arrayBuffer());
    let binary = ""; for (const b of bytes) binary += String.fromCharCode(b);
    const d = await post("/api/csv/upload", {filename:file.name, content_b64:btoa(binary)});
    $("factorySource").value = d.path; $("factoryUploaded").textContent = `已上传：${file.name}（${d.count} 个变量）`; return d.path;
  }
  $("btnFactoryInspect")?.addEventListener("click", async () => { try { const source=await ensureUpload(); const d=await post("/api/factory/inspect", {source}); render(d); show(true, "变量提取完成，可继续生成设备包"); } catch(e) { show(false, e.message); } });
  $("btnFactoryBuild")?.addEventListener("click", async () => { try { const source=await ensureUpload(); const d=await post("/api/factory/build", {source, output:$("factoryOutput").value || null}); render(d); show(true, `设备包已生成：${d.package}；场景阻断 ${d.scenario_report?.blocked?.length || 0}`); } catch(e) { show(false, e.message); } });
})();
