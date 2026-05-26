const state = {
  currentReport: "",
};

const els = {
  engineStatus: document.querySelector("#engineStatus"),
  symbolSelect: document.querySelector("#symbolSelect"),
  queryInput: document.querySelector("#queryInput"),
  runButton: document.querySelector("#runButton"),
  decisionLabel: document.querySelector("#decisionLabel"),
  confidenceValue: document.querySelector("#confidenceValue"),
  scoreValue: document.querySelector("#scoreValue"),
  symbolValue: document.querySelector("#symbolValue"),
  priceValue: document.querySelector("#priceValue"),
  dataQualityValue: document.querySelector("#dataQualityValue"),
  llmValue: document.querySelector("#llmValue"),
  asOfLabel: document.querySelector("#asOfLabel"),
  conflictLabel: document.querySelector("#conflictLabel"),
  riskBudget: document.querySelector("#riskBudget"),
  sectorLabel: document.querySelector("#sectorLabel"),
  agentGrid: document.querySelector("#agentGrid"),
  timeline: document.querySelector("#timeline"),
  riskGrid: document.querySelector("#riskGrid"),
  influenceGraph: document.querySelector("#influenceGraph"),
  lineageGrid: document.querySelector("#lineageGrid"),
  checkList: document.querySelector("#checkList"),
  warningList: document.querySelector("#warningList"),
  sourceLabel: document.querySelector("#sourceLabel"),
  marketAuditLabel: document.querySelector("#marketAuditLabel"),
  fundamentalAuditLabel: document.querySelector("#fundamentalAuditLabel"),
  barTable: document.querySelector("#barTable"),
  fundamentalTable: document.querySelector("#fundamentalTable"),
  reportOutput: document.querySelector("#reportOutput"),
  copyButton: document.querySelector("#copyButton"),
};

async function init() {
  await checkHealth();
  await loadSymbols();
  await runResearch();
}

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    if (res.ok) {
      els.engineStatus.classList.add("ok");
    }
  } catch {
    els.engineStatus.classList.remove("ok");
  }
}

async function loadSymbols() {
  const res = await fetch("/api/symbols");
  const data = await res.json();
  els.symbolSelect.innerHTML = data.symbols
    .map((item) => `<option value="${escapeHtml(item.symbol)}">${escapeHtml(item.symbol)} · ${escapeHtml(item.name)}</option>`)
    .join("");
  els.symbolSelect.value = "TSLA";
}

async function runResearch() {
  const symbol = els.symbolSelect.value || "TSLA";
  const query = els.queryInput.value.trim() || `分析 ${symbol} 未来半年走势`;
  els.runButton.disabled = true;
  els.runButton.querySelector("span:last-child").textContent = "推理中";
  try {
    const res = await fetch("/api/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol, query, horizon: "未来半年" }),
    });
    const report = await res.json();
    render(report);
  } catch (error) {
    els.reportOutput.textContent = `研究流程失败：${error.message}`;
  } finally {
    els.runButton.disabled = false;
    els.runButton.querySelector("span:last-child").textContent = "运行投委会";
  }
}

function render(report) {
  const context = report.context;
  const decision = report.decision;
  const debate = report.debate;
  state.currentReport = report.markdown;

  els.decisionLabel.textContent = decision.label;
  els.confidenceValue.textContent = `${decision.confidence}%`;
  els.scoreValue.textContent = debate.consensus_score;
  els.symbolValue.textContent = context.symbol;
  els.priceValue.textContent = `$${Number(context.price).toFixed(2)}`;
  els.dataQualityValue.textContent = `${context.data_quality ?? 0}`;
  els.llmValue.textContent = report.llm?.reachable ? "已连接" : "未连接";
  els.asOfLabel.textContent = context.as_of;
  els.conflictLabel.textContent = debate.conflicts[0] || "无重大冲突";
  els.riskBudget.textContent = decision.risk_budget;
  els.sectorLabel.textContent = context.sector;
  els.sourceLabel.textContent = context.source;
  els.reportOutput.textContent = report.markdown;

  renderAgents(report.opinions);
  renderTimeline(debate.reasoning_chain);
  renderRisk(report.risk_heatmap);
  renderInfluence(report.influence_graph);
  renderAudit(context.audit || {});
  renderLineage(context.lineage || []);
  renderChecks(context.audit?.checks || []);
  renderWarnings(context.warnings || []);
}

function renderAgents(opinions) {
  els.agentGrid.innerHTML = opinions
    .map((opinion) => {
      const evidence = opinion.evidence
        .slice(0, 2)
        .map(
          (item) => `
            <div class="evidence-item">
              <strong>${escapeHtml(item.label)} · ${escapeHtml(item.value)}</strong>
              <span>${escapeHtml(item.interpretation)}</span>
            </div>
          `
        )
        .join("");
      return `
        <article class="agent-card">
          <div class="agent-top">
            <div>
              <h3>${escapeHtml(opinion.agent)}</h3>
              <span>${escapeHtml(opinion.philosophy)}</span>
            </div>
            <div class="stance ${stanceClass(opinion.stance)}">${escapeHtml(opinion.stance)}</div>
          </div>
          <div class="score-row">
            <span>评分</span>
            <div class="score-bar" style="--score:${Number(opinion.score)}%"><span></span></div>
            <strong>${Number(opinion.score)}</strong>
          </div>
          <p class="summary">${escapeHtml(opinion.summary)}</p>
          <div class="evidence-list">${evidence}</div>
        </article>
      `;
    })
    .join("");
}

function renderTimeline(items) {
  els.timeline.innerHTML = items
    .map(
      (item, index) => `
        <div class="timeline-item" data-index="${index + 1}">
          <strong>${escapeHtml(item.owner)}</strong>
          <span>${escapeHtml(item.finding)}</span>
        </div>
      `
    )
    .join("");
}

function renderRisk(items) {
  els.riskGrid.innerHTML = items
    .map(
      (item) => `
        <div class="risk-cell ${escapeHtml(item.level)}">
          <span>${escapeHtml(item.label)}</span>
          <strong>${escapeHtml(item.value)}</strong>
        </div>
      `
    )
    .join("");
}

function renderInfluence(items) {
  els.influenceGraph.innerHTML = items
    .map(
      (item) => `
        <div class="graph-edge">
          <strong>${escapeHtml(item.from)} → ${escapeHtml(item.to)}</strong>
          <span>${escapeHtml(item.effect)}</span>
        </div>
      `
    )
    .join("");
}

function renderLineage(items) {
  els.lineageGrid.innerHTML = (items.length ? items : [{ layer: "none", source: "未记录", status: "error", detail: "没有数据血缘" }])
    .map(
      (item) => `
        <div class="lineage-item ${escapeHtml(item.status)}">
          <strong>${escapeHtml(item.layer)} · ${escapeHtml(item.status)}</strong>
          <span>${escapeHtml(item.source)}<br>${escapeHtml(item.detail)}</span>
        </div>
      `
    )
    .join("");
}

function renderAudit(audit) {
  const market = audit.market || {};
  const fundamentals = audit.fundamentals || {};
  els.marketAuditLabel.textContent = market.status
    ? `${market.status} · ${market.bar_count || 0} bars · ${market.latest_date || "--"}`
    : "--";
  els.fundamentalAuditLabel.textContent = fundamentals.cik
    ? `CIK ${fundamentals.cik} · ${fundamentals.latest_filing_date || "--"}`
    : fundamentals.status || "--";

  renderBarTable(market.latest_bars || []);
  renderFundamentalTable(fundamentals.facts || [], fundamentals.derived || []);
}

function renderBarTable(bars) {
  if (!bars.length) {
    els.barTable.innerHTML = emptyTable("没有可展示的行情样本");
    return;
  }
  els.barTable.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>日期</th>
          <th>收盘价</th>
          <th>成交量</th>
        </tr>
      </thead>
      <tbody>
        ${bars
          .map(
            (bar) => `
              <tr>
                <td>${escapeHtml(bar.date)}</td>
                <td>${formatNumber(bar.close, 2)}</td>
                <td>${formatNumber(bar.volume, 0)}</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function renderFundamentalTable(facts, derived) {
  const rows = [
    ...facts
      .filter((item) => item.value !== null && item.value !== undefined)
      .slice(0, 7)
      .map((item) => ({
        label: item.label,
        value: formatCompact(item.value),
        source: item.unit || "fact",
      })),
    ...derived.slice(0, 7).map((item) => ({
      label: item.metric,
      value: formatNumber(item.value, 4),
      source: "derived",
    })),
  ];
  if (!rows.length) {
    els.fundamentalTable.innerHTML = emptyTable("没有可展示的财报事实");
    return;
  }
  els.fundamentalTable.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>字段</th>
          <th>值</th>
          <th>类型</th>
        </tr>
      </thead>
      <tbody>
        ${rows
          .map(
            (row) => `
              <tr>
                <td>${escapeHtml(row.label)}</td>
                <td>${escapeHtml(row.value)}</td>
                <td>${escapeHtml(row.source)}</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function renderChecks(items) {
  els.checkList.innerHTML = (items.length ? items : [{ name: "No checks", status: "warn", detail: "没有审查记录" }])
    .map(
      (item) => `
        <div class="check-item ${escapeHtml(item.status)}">
          <strong>${escapeHtml(item.name)} · ${escapeHtml(item.status)}</strong>
          <span>${escapeHtml(item.detail)}</span>
        </div>
      `
    )
    .join("");
}

function renderWarnings(items) {
  els.warningList.innerHTML = (items.length ? items : ["暂无明显数据缺口"])
    .map(
      (item) => `
        <div class="warning-item">
          <strong>Data Gap</strong>
          <span>${escapeHtml(item)}</span>
        </div>
      `
    )
    .join("");
}

function emptyTable(message) {
  return `
    <table>
      <tbody>
        <tr>
          <td>${escapeHtml(message)}</td>
        </tr>
      </tbody>
    </table>
  `;
}

function formatNumber(value, digits = 2) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "--";
  return number.toLocaleString("en-US", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits > 0 ? Math.min(digits, 2) : 0,
  });
}

function formatCompact(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "--";
  return Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(number);
}

function stanceClass(stance) {
  if (stance.includes("积极") || stance.includes("看多")) return "positive";
  if (stance.includes("谨慎")) return "careful";
  if (stance.includes("回避")) return "avoid";
  return "neutral";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

els.runButton.addEventListener("click", runResearch);
els.symbolSelect.addEventListener("change", () => {
  els.queryInput.value = `分析 ${els.symbolSelect.value} 未来半年走势`;
});
els.copyButton.addEventListener("click", async () => {
  if (!state.currentReport) return;
  await navigator.clipboard.writeText(state.currentReport);
  els.copyButton.querySelector("span:last-child").textContent = "已复制";
  setTimeout(() => {
    els.copyButton.querySelector("span:last-child").textContent = "复制";
  }, 1200);
});

init();
