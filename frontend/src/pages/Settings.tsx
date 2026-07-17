import { useState, useEffect, useCallback } from "react";
import { KeyRound, Sparkles, ShieldCheck, Check, Trash2, Terminal, ScrollText, Loader2, Plus, Rss, ChevronDown, Pencil } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { GlassCard } from "@/components/ui/GlassCard";
import { toast } from "sonner";
import { loadLlm, saveLlm, clearLlm } from "@/lib/llm";
import { loadAccessKey, saveAccessKey, api, ApiError, type EventRules, type EventRule, type NewsSourcesConfig, type NewsSource } from "@/lib/api";
import { subscriptionModels, apiModels, PROVIDER_BASE, isCliProvider, aiModels, type ProviderId } from "@/lib/ai-models";

export function Settings() {
  const existing = loadLlm();
  const existingIsCli = existing ? isCliProvider(existing.provider) : false;

  const [mode, setMode] = useState<"api" | "subscription">(existing && existingIsCli ? "subscription" : "api");
  // 订阅：选中的 CLI model id
  const [cliId, setCliId] = useState(existing && existingIsCli ? existing.model : "");
  // API：选中的模型 id + 可编辑的 baseURL / model / key
  const firstApi = apiModels[0];
  const [apiId, setApiId] = useState(existing && !existingIsCli ? existing.model : firstApi.id);
  const [baseURL, setBaseURL] = useState(existing && !existingIsCli ? existing.baseURL : (PROVIDER_BASE[firstApi.provider] || ""));
  const [modelName, setModelName] = useState(existing && !existingIsCli ? existing.model : firstApi.id);
  const [apiKey, setApiKey] = useState(existing && !existingIsCli ? existing.apiKey : "");
  // 后端访问密钥（对应部署时的 VR_API_KEY）；本机自用不设鉴权时留空
  const [accessKey, setAccessKey] = useState(loadAccessKey());

  const providerOf = (id: string): ProviderId => aiModels.find((m) => m.id === id)?.provider ?? "openai-compatible";

  const pickApiModel = (id: string) => {
    const m = apiModels.find((x) => x.id === id);
    if (!m) return;
    setApiId(id);
    setModelName(id);
    setBaseURL(PROVIDER_BASE[m.provider] || "");
  };

  const saveApi = () => {
    if (!baseURL.trim() || !apiKey.trim() || !modelName.trim()) {
      toast.error("请填完 Base URL、API Key、Model");
      return;
    }
    saveLlm({ provider: providerOf(apiId), baseURL: baseURL.trim(), apiKey: apiKey.trim(), model: modelName.trim() });
    toast.success("已保存到本地，全站「问 AI / 复盘」现在可用");
  };

  const saveSubscription = () => {
    const m = subscriptionModels.find((x) => x.id === cliId);
    if (!m || m.comingSoon) {
      toast.error("请选择一个可用的订阅（暂不支持标「即将支持」的）");
      return;
    }
    saveLlm({ provider: m.provider, baseURL: "", apiKey: "", model: m.id });
    toast.success(`已选「${m.name}」订阅，全站「问 AI / 复盘」将调用本机 ${m.name}`);
  };

  const forget = () => {
    clearLlm();
    setApiKey("");
    setCliId("");
    toast.success("已清除本地配置");
  };

  const saveAccess = () => {
    const k = accessKey.trim();
    saveAccessKey(k);
    setAccessKey(k);
    toast.success(k ? "已保存后端访问密钥（存本地）" : "已清除后端访问密钥");
  };

  return (
    <div>
      <PageHeader title="后台管理" subtitle="AI 接入 · 新闻源 · 公告规则 · 访问密钥，集中一处管理" />

      <div className="mb-4 flex items-start gap-2 rounded-lg border border-success/25 bg-success/5 p-3 text-xs text-muted-foreground">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-success" />
        <span>API key <b className="text-foreground">只存在你本地浏览器</b>，仅在你提问时发给你自己的后端去调模型，不上传、不进仓库。所有分析由你的模型给出，本产品不校准。</span>
      </div>

      {/* 两种接入方式 */}
      <div className="mb-4 grid gap-3 sm:grid-cols-2">
        <GlassCard glow={mode === "subscription"} onClick={() => setMode("subscription")}
          className={mode === "subscription" ? "ring-1 ring-primary/40" : "opacity-80"}>
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-primary" />
            <h3 className="font-semibold">订阅接入</h3>
            {mode === "subscription" && <Check className="ml-auto h-4 w-4 text-primary" />}
          </div>
          <p className="mt-1 text-xs text-muted-foreground">调本机已登录的 AI CLI（Claude Code / Qwen / DeepSeek / Codex…），用订阅额度，<b className="text-foreground">免 API key</b>。需后端在本机跑。</p>
        </GlassCard>

        <GlassCard glow={mode === "api"} onClick={() => setMode("api")}
          className={mode === "api" ? "ring-1 ring-primary/40" : "opacity-80"}>
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-primary" />
            <h3 className="font-semibold">API 接入</h3>
            {mode === "api" && <Check className="ml-auto h-4 w-4 text-primary" />}
          </div>
          <p className="mt-1 text-xs text-muted-foreground">粘贴 API key，支持 DeepSeek / 豆包 / MiniMax / OpenAI / OpenRouter / 任意兼容端点。<b className="text-foreground">现已可用。</b></p>
        </GlassCard>
      </div>

      <GlassCard>
        {mode === "subscription" ? (
          <div className="space-y-3 text-sm">
            <p className="text-xs text-muted-foreground">
              选一个你本机已安装并登录的 CLI。Investment-Ann-List 后端会用它以你的订阅额度作答，<b className="text-foreground">不用填 key</b>。
              <span className="text-muted-foreground/60">（仅当后端跑在你本机时可用；复盘 / 今日要点 / 个股问 AI 等场景。）</span>
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {subscriptionModels.map((m) => {
                const on = cliId === m.id;
                return (
                  <button key={m.id} disabled={m.comingSoon} onClick={() => setCliId(m.id)}
                    className={`flex items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left transition-colors ${
                      m.comingSoon
                        ? "cursor-not-allowed border-border/50 opacity-40"
                        : on
                        ? "border-primary/50 bg-primary/10"
                        : "border-border hover:bg-muted/40"
                    }`}>
                    <Terminal className={`h-4 w-4 shrink-0 ${on ? "text-primary" : "text-muted-foreground"}`} />
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 font-medium">
                        {m.name}
                        {m.comingSoon && <span className="rounded bg-muted/60 px-1 py-0.5 text-[9px] text-muted-foreground">即将支持</span>}
                        {on && <Check className="h-3.5 w-3.5 text-primary" />}
                      </div>
                      <div className="truncate text-[11px] text-muted-foreground">{m.description}</div>
                    </div>
                  </button>
                );
              })}
            </div>
            <div className="flex items-center gap-2 pt-1">
              <button onClick={saveSubscription} className="inline-flex items-center gap-1.5 rounded-lg bg-primary/15 px-4 py-2 text-sm font-medium text-primary shadow-glow hover:bg-primary/25">
                保存
              </button>
              {existing && (
                <button onClick={forget} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:text-destructive">
                  <Trash2 className="h-4 w-4" /> 清除
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-4 text-sm">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">选择模型</label>
              <select value={apiId} onChange={(e) => pickApiModel(e.target.value)}
                className="w-full rounded-lg border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50">
                {apiModels.map((m) => (
                  <option key={m.id} value={m.id}>{m.name} —— {m.description}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">Base URL</label>
              <input value={baseURL} onChange={(e) => setBaseURL(e.target.value)} placeholder="https://api.deepseek.com"
                className="w-full rounded-lg border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50" />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">Model</label>
              <input value={modelName} onChange={(e) => setModelName(e.target.value)} placeholder="模型名称（豆包填 ep-… 接入点 ID）"
                className="w-full rounded-lg border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50" />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-muted-foreground">API Key</label>
              <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="sk-…"
                className="w-full rounded-lg border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50" />
            </div>

            <div className="flex items-center gap-2">
              <button onClick={saveApi} className="inline-flex items-center gap-1.5 rounded-lg bg-primary/15 px-4 py-2 text-sm font-medium text-primary shadow-glow hover:bg-primary/25">
                保存（存本地）
              </button>
              {existing && (
                <button onClick={forget} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:text-destructive">
                  <Trash2 className="h-4 w-4" /> 清除
                </button>
              )}
            </div>
          </div>
        )}
      </GlassCard>

      {/* 后端访问密钥：仅当后端部署时设置了 VR_API_KEY（公网防蹭用）才需要填 */}
      <GlassCard className="mt-4">
        <h3 className="mb-1 flex items-center gap-1.5 text-sm font-semibold">
          <KeyRound className="h-4 w-4 text-primary" /> 后端访问密钥（可选）
        </h3>
        <p className="mb-3 text-xs text-muted-foreground">
          仅当后端部署时设置了 <code className="rounded bg-muted/50 px-1">VR_API_KEY</code>（公网部署防蹭用）才需要填，填后端同一个值；
          本机自用没设鉴权就留空。同样只存本地浏览器。
        </p>
        <div className="flex items-center gap-2">
          <input type="password" value={accessKey} onChange={(e) => setAccessKey(e.target.value)} placeholder="与后端 VR_API_KEY 保持一致"
            className="flex-1 rounded-lg border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50" />
          <button onClick={saveAccess} className="rounded-lg bg-primary/15 px-4 py-2 text-sm font-medium text-primary hover:bg-primary/25">
            保存
          </button>
        </div>
      </GlassCard>

      {/* 公告事件规则编辑：迁移自 investment-news 的 renderRulesTab */}
      <div className="mt-4">
        <EventRulesEditor />
      </div>

      {/* 新闻源管理：news_sources.json 的增删改 */}
      <div className="mt-4">
        <NewsSourcesEditor />
      </div>
    </div>
  );
}

// ============================================================================
// 公告事件规则编辑器：管理沪深/港股的事件评分规则（正则 + 分数 + 信号）。
// 迁移自 investment-news index.html 的 renderRulesTab，改为 React 版本。
// 规则保存在后端 event_rules.json，刷新公告后生效。
// ============================================================================
const SIGNALS = ["GREEN", "RED", "YELLOW", "GRAY"];

function EventRulesEditor() {
  const [rules, setRules] = useState<EventRules | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true); setErr(null);
    try { setRules(await api.eventRules()); }
    catch (e) { setErr(e instanceof ApiError ? e.message : "加载规则失败"); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const updateRule = (group: "cn" | "hk", idx: number, patch: Partial<EventRule>) => {
    if (!rules) return;
    const next = { ...rules };
    next[group] = next[group].map((r, i) => (i === idx ? { ...r, ...patch } : r));
    setRules(next);
  };

  const addRule = (group: "cn" | "hk") => {
    if (!rules) return;
    const newRule: EventRule = {
      id: `NEW_${Date.now()}`, name: "新规则", category: "其它",
      score: 5, signal: "GRAY", priority: "P4", regex: ["新关键词"],
    };
    setRules({ ...rules, [group]: [...rules[group], newRule] });
  };

  const removeRule = (group: "cn" | "hk", idx: number) => {
    if (!rules) return;
    const next = { ...rules };
    next[group] = next[group].filter((_, i) => i !== idx);
    setRules(next);
  };

  const save = async () => {
    if (!rules) return;
    setSaving(true);
    try {
      await api.saveEventRules(rules);
      toast.success("规则已保存，刷新公告后生效");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "保存失败");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <GlassCard>
        <p className="flex items-center gap-2 py-4 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> 加载事件规则…
        </p>
      </GlassCard>
    );
  }
  if (err || !rules) {
    return (
      <GlassCard>
        <p className="py-4 text-sm text-danger">{err || "规则加载失败"}</p>
      </GlassCard>
    );
  }

  const groups: { key: "cn" | "hk"; name: string; accent: string }[] = [
    { key: "cn", name: "沪深 A股", accent: "#e74c3c" },
    { key: "hk", name: "香港联交所", accent: "#f39c12" },
  ];

  return (
    <GlassCard>
      <h3 className="mb-1 flex items-center gap-1.5 text-sm font-semibold">
        <ScrollText className="h-4 w-4 text-primary" /> 公告事件规则
      </h3>
      <p className="mb-4 text-xs text-muted-foreground">
        管理沪深/港股公告的事件评分规则（正则匹配 + 分数 + 信号）。保存后需刷新公告才生效。≥7 分为热点。
      </p>

      {/* 排除规则 */}
      <div className="mb-4">
        <label className="mb-1.5 block text-xs font-medium text-muted-foreground">排除关键词（命中即丢弃，每行一条正则）</label>
        <textarea
          value={rules.exclude.join("\n")}
          onChange={(e) => setRules({ ...rules, exclude: e.target.value.split("\n").filter(Boolean) })}
          rows={3}
          className="w-full rounded-lg border border-border bg-black/20 px-3 py-2 font-mono text-xs outline-none focus:border-primary/50"
        />
      </div>

      {/* 两组规则 */}
      <div className="space-y-4">
        {groups.map(({ key, name, accent }) => (
          <div key={key} className="rounded-lg border border-border/50 p-3">
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-sm font-bold" style={{ color: accent }}>{name}</h4>
              <button onClick={() => addRule(key)}
                className="flex items-center gap-1 rounded bg-muted/50 px-2 py-1 text-xs hover:bg-muted">
                <Plus className="h-3 w-3" /> 添加规则
              </button>
            </div>
            <div className="space-y-2">
              {rules[key].map((r, idx) => (
                <div key={idx} className="rounded border border-border/40 bg-black/10 p-2 text-xs">
                  <div className="mb-1.5 flex flex-wrap items-center gap-2">
                    <input value={r.name} onChange={(e) => updateRule(key, idx, { name: e.target.value })}
                      placeholder="规则名" className="min-w-[100px] flex-1 rounded border border-border bg-black/20 px-2 py-1 outline-none focus:border-primary/50" />
                    <input type="number" value={r.score} min={1} max={10}
                      onChange={(e) => updateRule(key, idx, { score: parseInt(e.target.value) || 0 })}
                      className="w-16 rounded border border-border bg-black/20 px-2 py-1 outline-none focus:border-primary/50" title="分数" />
                    <select value={r.signal} onChange={(e) => updateRule(key, idx, { signal: e.target.value })}
                      className="rounded border border-border bg-black/20 px-1 py-1 outline-none">
                      {SIGNALS.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                    <input value={r.category} onChange={(e) => updateRule(key, idx, { category: e.target.value })}
                      placeholder="分类" className="w-24 rounded border border-border bg-black/20 px-2 py-1 outline-none focus:border-primary/50" />
                    <button onClick={() => removeRule(key, idx)}
                      className="rounded p-1 text-muted-foreground hover:text-danger" title="删除">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <textarea
                    value={r.regex.join("\n")}
                    onChange={(e) => updateRule(key, idx, { regex: e.target.value.split("\n").filter(Boolean) })}
                    rows={2}
                    placeholder="正则（每行一条）"
                    className="w-full rounded border border-border bg-black/20 px-2 py-1 font-mono text-[11px] outline-none focus:border-primary/50"
                  />
                </div>
              ))}
              {rules[key].length === 0 && (
                <p className="py-2 text-center text-xs text-muted-foreground">暂无规则，点击「添加规则」</p>
              )}
            </div>
          </div>
        ))}
      </div>

      <button onClick={save} disabled={saving}
        className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-primary/15 px-4 py-2 text-sm font-medium text-primary shadow-glow hover:bg-primary/25 disabled:opacity-50">
        {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
        保存全部规则
      </button>
    </GlassCard>
  );
}

// ============================================================================
// 新闻源管理器：管理 news_sources.json 的 RSS 源（按赛道分组，增删改）。
// 迁移自 investment-news index.html 的 renderSourcesTab，改为 React 版本。
// 保存后需刷新资讯雷达才生效。
// ============================================================================
function NewsSourcesEditor() {
  const [cfg, setCfg] = useState<NewsSourcesConfig | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);
  // 新增源表单
  const [newName, setNewName] = useState("");
  const [newHint, setNewHint] = useState("");
  const [newUrl, setNewUrl] = useState("");
  // 编辑中的源（key=hint+index）
  const [editing, setEditing] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editUrl, setEditUrl] = useState("");

  const load = useCallback(async () => {
    setLoading(true); setErr(null);
    try {
      const data = await api.newsSources();
      setCfg(data);
      if (data.industries.length > 0) {
        setNewHint(data.industries[0].key);
        setExpanded(data.industries[0].key);
      }
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "加载新闻源失败");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const save = async (next: NewsSourcesConfig) => {
    setSaving(true);
    try {
      await api.saveNewsSources(next);
      setCfg(next);
      toast.success("新闻源已保存，刷新资讯雷达后生效");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "保存失败");
    } finally {
      setSaving(false);
    }
  };

  const addSource = () => {
    if (!cfg) return;
    if (!newName.trim() || !newUrl.trim()) {
      toast.error("请填写名称和 URL"); return;
    }
    const src: NewsSource = { name: newName.trim(), hint: newHint, type: "rss", url: newUrl.trim() };
    save({ ...cfg, sources: [...cfg.sources, src] });
    setNewName(""); setNewUrl("");
  };

  const removeSource = (hint: string, idx: number) => {
    if (!cfg) return;
    // 找到在 sources 数组中的真实索引
    let cnt = 0, realIdx = -1;
    for (let i = 0; i < cfg.sources.length; i++) {
      if (cfg.sources[i].hint === hint) {
        if (cnt === idx) { realIdx = i; break; }
        cnt++;
      }
    }
    if (realIdx < 0) return;
    const s = cfg.sources[realIdx];
    if (!confirm(`确认删除源「${s.name}」？`)) return;
    const next = { ...cfg, sources: cfg.sources.filter((_, i) => i !== realIdx) };
    save(next);
  };

  const startEdit = (hint: string, idx: number, s: NewsSource) => {
    setEditing(`${hint}-${idx}`);
    setEditName(s.name);
    setEditUrl(s.url);
  };

  const confirmEdit = (hint: string, idx: number) => {
    if (!cfg) return;
    let cnt = 0, realIdx = -1;
    for (let i = 0; i < cfg.sources.length; i++) {
      if (cfg.sources[i].hint === hint) {
        if (cnt === idx) { realIdx = i; break; }
        cnt++;
      }
    }
    if (realIdx < 0) return;
    const next = { ...cfg, sources: cfg.sources.map((s, i) =>
      i === realIdx ? { ...s, name: editName.trim(), url: editUrl.trim() } : s
    )};
    save(next);
    setEditing(null);
  };

  if (loading) {
    return (
      <GlassCard>
        <p className="flex items-center gap-2 py-4 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> 加载新闻源…
        </p>
      </GlassCard>
    );
  }
  if (err || !cfg) {
    return (
      <GlassCard>
        <p className="py-4 text-sm text-danger">{err || "新闻源加载失败"}</p>
      </GlassCard>
    );
  }

  // 按赛道分组
  const byHint: Record<string, NewsSource[]> = {};
  for (const s of cfg.sources) {
    (byHint[s.hint] = byHint[s.hint] || []).push(s);
  }

  return (
    <GlassCard>
      <h3 className="mb-1 flex items-center gap-1.5 text-sm font-semibold">
        <Rss className="h-4 w-4 text-primary" /> 新闻源管理
      </h3>
      <p className="mb-4 text-xs text-muted-foreground">
        管理 12 赛道的 RSS 源（{cfg.sources.length} 个）。保存后需刷新资讯雷达才生效。
      </p>

      {/* 添加新源 */}
      <div className="mb-4 rounded-lg border border-border/50 p-3">
        <div className="mb-2 text-xs font-medium text-muted-foreground">添加新数据源</div>
        <div className="grid gap-2 sm:grid-cols-2">
          <input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="名称"
            className="rounded border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50" />
          <select value={newHint} onChange={(e) => setNewHint(e.target.value)}
            className="rounded border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50">
            {cfg.industries.map((ind) => (
              <option key={ind.key} value={ind.key}>{ind.name}</option>
            ))}
          </select>
          <input value={newUrl} onChange={(e) => setNewUrl(e.target.value)} placeholder="RSS URL"
            className="rounded border border-border bg-black/20 px-3 py-2 text-sm outline-none focus:border-primary/50 sm:col-span-2" />
        </div>
        <button onClick={addSource} disabled={saving}
          className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-primary/15 px-3 py-1.5 text-sm font-medium text-primary hover:bg-primary/25 disabled:opacity-50">
          <Plus className="h-4 w-4" /> 添加
        </button>
      </div>

      {/* 按赛道分组的源列表 */}
      <div className="space-y-2">
        {cfg.industries.map((ind) => {
          const list = byHint[ind.key] || [];
          const isOpen = expanded === ind.key;
          return (
            <div key={ind.key} className="overflow-hidden rounded-lg border border-border/40">
              <button
                onClick={() => setExpanded(isOpen ? null : ind.key)}
                className="flex w-full items-center gap-2 px-3 py-2.5 text-left text-sm font-semibold"
                style={{ color: ind.accent }}>
                <span className="h-2 w-2 rounded-full" style={{ background: ind.accent }} />
                <span>{ind.name}</span>
                <span className="text-xs font-normal text-muted-foreground">({list.length} 个源)</span>
                <ChevronDown className={`ml-auto h-4 w-4 text-muted-foreground transition-transform ${isOpen ? "" : "-rotate-90"}`} />
              </button>
              {isOpen && (
                <div className="border-t border-border/40">
                  {list.length === 0 ? (
                    <p className="px-3 py-3 text-xs italic text-muted-foreground">暂无数据源</p>
                  ) : (
                    list.map((s, idx) => (
                      <div key={idx} className="flex items-center gap-2 border-t border-border/30 px-3 py-2 text-xs">
                        {editing === `${ind.key}-${idx}` ? (
                          <>
                            <input value={editName} onChange={(e) => setEditName(e.target.value)}
                              className="min-w-[100px] flex-1 rounded border border-border bg-black/20 px-2 py-1 outline-none focus:border-primary/50" />
                            <input value={editUrl} onChange={(e) => setEditUrl(e.target.value)}
                              className="flex-1 rounded border border-border bg-black/20 px-2 py-1 outline-none focus:border-primary/50" />
                            <button onClick={() => confirmEdit(ind.key, idx)}
                              className="rounded bg-primary/15 px-2 py-1 text-primary hover:bg-primary/25">✓</button>
                            <button onClick={() => setEditing(null)}
                              className="rounded px-2 py-1 text-muted-foreground hover:text-foreground">✕</button>
                          </>
                        ) : (
                          <>
                            <span className="min-w-[120px] font-medium">{s.name}</span>
                            <span className="flex-1 truncate font-mono text-[11px] text-muted-foreground">{s.url}</span>
                            <button onClick={() => startEdit(ind.key, idx, s)}
                              className="rounded p-1 text-muted-foreground hover:text-foreground" title="编辑">
                              <Pencil className="h-3.5 w-3.5" />
                            </button>
                            <button onClick={() => removeSource(ind.key, idx)}
                              className="rounded p-1 text-muted-foreground hover:text-danger" title="删除">
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
      {saving && (
        <p className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
          <Loader2 className="h-3.5 w-3.5 animate-spin" /> 保存中…
        </p>
      )}
    </GlassCard>
  );
}
