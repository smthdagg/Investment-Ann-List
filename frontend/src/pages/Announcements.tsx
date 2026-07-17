import { useState, useEffect, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { FileText, RefreshCw, Loader2, ExternalLink, FileDown, AlertCircle, Flame } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/ui/PageHeader";
import { GlassCard } from "@/components/ui/GlassCard";
import { Disclaimer } from "@/components/ui/Disclaimer";
import { api, ApiError, type AnnouncementsData, type AnnouncementItem, type AnnouncementGroup } from "@/lib/api";
import { cn } from "@/lib/utils";

// 情绪 -> 图标 + 颜色
function sentimentIcon(sentiment?: string): { icon: string; color: string } {
  if (sentiment === "积极") return { icon: "🟢", color: "text-success" };
  if (sentiment === "消极") return { icon: "🔴", color: "text-danger" };
  return { icon: "🟡", color: "text-warning" };
}

// 单条公告卡片
function AnnouncementRow({ it, accent }: { it: AnnouncementItem; accent: string }) {
  const { icon, color } = sentimentIcon(it.sentiment);
  return (
    <div className="flex items-start gap-2 border-b border-border/40 py-2.5 text-sm last:border-0">
      <span className="mt-0.5 shrink-0">{icon}</span>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-baseline gap-x-2">
          <span className="font-semibold" style={{ color: accent }}>[{it.code}]</span>
          <span className="font-medium">{it.company}</span>
          <span className="text-muted-foreground">·</span>
          <span className="flex-1">{it.summary_zh || it.title}</span>
          <span className="shrink-0 rounded bg-muted/60 px-1.5 py-0.5 text-xs font-semibold">{it.score}分</span>
        </div>
        <div className={cn("mt-0.5 text-xs text-muted-foreground", color)}>
          {it.date}{it.time ? ` ${it.time}` : ""} · {it.category || ""} · {it.sentiment || "中性"}
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-1">
        {it.pdf_url && (
          <a href={it.pdf_url} target="_blank" rel="noopener noreferrer" title="PDF"
            className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground">
            <FileDown className="h-3.5 w-3.5" />
          </a>
        )}
        {it.cninfo_url && (
          <a href={it.cninfo_url} target="_blank" rel="noopener noreferrer" title="原文"
            className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground">
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </div>
  );
}

// 分类配色（事件分类卡片标题色，像新闻赛道 accent）
const CATEGORY_COLORS: Record<string, string> = {
  "资产重组": "#ff5a1f",
  "控制权变更": "#ff5a1f",
  "业绩报告": "#22d3ee",
  "增减持": "#14b8a6",
  "重大合同": "#3b82f6",
  "处罚监管": "#ef4444",
  "诉讼仲裁": "#ef4444",
  "治理": "#a855f7",
  "公司治理": "#a855f7",
  "人事变动": "#f39c12",
  "融资股权": "#84cc16",
  "退市风险": "#ef4444",
  "停牌": "#eab308",
  "其它": "#64748b",
};
function categoryColor(cat: string): string {
  return CATEGORY_COLORS[cat] || "#64748b";
}

// 事件分类卡片（像新闻赛道卡片：一个分类一个卡，热点优先）
function CategoryCard({ category, items }: { category: string; items: AnnouncementItem[] }) {
  const accent = categoryColor(category);
  const hot = items.filter((it) => it.hot);
  // 热点优先，再按 score 降序
  const sorted = [...items].sort((a, b) => Number(!!b.hot) - Number(!!a.hot) || (b.score || 0) - (a.score || 0));
  return (
    <GlassCard key={category} className="flex flex-col">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-base font-bold">
          <Flame className="h-4 w-4" style={{ color: accent }} />
          <span style={{ color: accent }}>{category}</span>
          <span className="text-sm font-normal text-muted-foreground">
            {items.length} 条{hot.length > 0 && ` · 热点 ${hot.length}`}
          </span>
        </h3>
      </div>
      {sorted.length === 0 ? (
        <p className="py-6 text-center text-sm text-muted-foreground">暂无公告</p>
      ) : (
        <div className="flex-1 overflow-y-auto pr-1" style={{ maxHeight: "480px" }}>
          {sorted.slice(0, 15).map((it, i) => <AnnouncementRow key={i} it={it} accent={accent} />)}
        </div>
      )}
    </GlassCard>
  );
}

// 单交易所详情（全部公告，热点优先）
function ExchangeDetail({ group }: { group: AnnouncementGroup }) {
  const sorted = [...group.items].sort((a, b) => (b.score || 0) - (a.score || 0));
  const hot = sorted.filter((it) => it.hot);
  const rest = sorted.filter((it) => !it.hot);
  return (
    <div className="space-y-4">
      <Link to="/announcements" className="text-sm text-primary hover:underline">← 返回公告总看板</Link>
      <GlassCard>
        <h2 className="mb-1 text-lg font-bold" style={{ color: group.accent }}>
          <Flame className="mr-2 inline h-5 w-5" />{group.name} 热点公告
        </h2>
        <p className="mb-3 text-sm text-muted-foreground">{hot.length} 条热点 · 共 {group.total} 条</p>
        {hot.length === 0 ? (
          <p className="py-6 text-center text-sm text-muted-foreground">暂无热点公告</p>
        ) : (
          <div>{hot.map((it, i) => <AnnouncementRow key={i} it={it} accent={group.accent} />)}</div>
        )}
      </GlassCard>
      {rest.length > 0 && (
        <GlassCard>
          <h2 className="mb-3 text-lg font-bold">全部公告（非热点，{rest.length} 条）</h2>
          <div>{rest.map((it, i) => <AnnouncementRow key={i} it={it} accent={group.accent} />)}</div>
        </GlassCard>
      )}
    </div>
  );
}

export function Announcements() {
  const { exchange } = useParams<{ exchange?: string }>();
  const [data, setData] = useState<AnnouncementsData | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [refreshMsg, setRefreshMsg] = useState("");

  const load = useCallback(async () => {
    setLoading(true); setErr(null);
    try { setData(await api.announcementsData()); }
    catch (e) { setErr(e instanceof ApiError ? e.message : "加载失败"); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const refresh = async () => {
    if (refreshing) return;
    setRefreshing(true); setErr(null); setRefreshMsg("抓取中…");
    // 进度提示轮播（公告刷新约 2-3 分钟）
    let elapsed = 0;
    const timer = setInterval(() => {
      elapsed += 3;
      const hints = ["抓取中…", "事件评分中…", "汇总中…"];
      const idx = Math.min(Math.floor(elapsed / 20), hints.length - 1);
      setRefreshMsg(`${hints[idx]} ${elapsed}s`);
    }, 3000);
    try {
      const r = await api.announcementsRefresh();
      if (r.ok) {
        toast.success("公告刷新完成");
        await load();
      } else if (r.busy) {
        toast.error(r.error || "公告刷新正在进行中，请稍候");
      } else {
        toast.error(r.error || "刷新失败");
      }
    } catch (e) {
      // 409 并发拒绝
      if (e instanceof ApiError && e.status === 409) {
        toast.error("公告刷新正在进行中，请等待当前刷新完成");
      } else {
        toast.error(e instanceof ApiError ? e.message : "刷新失败");
      }
    } finally {
      clearInterval(timer);
      setRefreshing(false);
      setRefreshMsg("");
    }
  };

  const groups: AnnouncementGroup[] = data?.industries || [];
  const hasData = !!data?.fetch_time;

  // 按事件分类聚合（像新闻按赛道分组）
  const allItems: AnnouncementItem[] = groups.flatMap((g) => g.items);
  const categoryMap = new Map<string, AnnouncementItem[]>();
  for (const it of allItems) {
    const cat = it.category || "其它";
    if (!categoryMap.has(cat)) categoryMap.set(cat, []);
    categoryMap.get(cat)!.push(it);
  }
  // 分类排序：热点数多的在前，再按总条数
  const categories = Array.from(categoryMap.entries())
    .sort((a, b) => {
      const hotA = a[1].filter((it) => it.hot).length;
      const hotB = b[1].filter((it) => it.hot).length;
      return hotB - hotA || b[1].length - a[1].length;
    });

  // 单交易所详情
  if (exchange) {
    const group = groups.find((g) => g.key === exchange);
    return (
      <div>
        <PageHeader title="重要公告" subtitle="沪深港交易所公告 · 事件评分引擎自动识别热点" />
        {loading ? (
          <p className="flex items-center gap-2 py-8 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" /> 加载中…
          </p>
        ) : !group ? (
          <GlassCard><p className="py-6 text-center text-sm text-muted-foreground">未找到该交易所，<Link to="/announcements" className="text-primary hover:underline">返回总看板</Link></p></GlassCard>
        ) : <ExchangeDetail group={group} />}
        <Disclaimer />
      </div>
    );
  }

  // 总看板
  return (
    <div>
      <PageHeader
        title="重要公告"
        subtitle={hasData
          ? `共 ${data?.stats.total || 0} 条 · 热点 ${data?.stats.hot || 0} 条 · ${data?.fetch_time || ""}`
          : "沪深港交易所公告 · 事件评分引擎自动识别热点"}
        actions={
          <button onClick={refresh} disabled={refreshing}
            className="flex items-center gap-1.5 rounded-lg border border-border bg-muted/40 px-3 py-1.5 text-sm font-medium transition-colors hover:bg-muted disabled:opacity-50">
            {refreshing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            {refreshing ? (refreshMsg || "刷新中") : "刷新公告"}
          </button>
        }
      />

      {err ? (
        <GlassCard>
          <p className="flex items-center gap-2 py-6 text-sm text-danger">
            <AlertCircle className="h-4 w-4" /> {err}
          </p>
        </GlassCard>
      ) : loading ? (
        <p className="flex items-center gap-2 py-8 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" /> 加载中…
        </p>
      ) : !hasData ? (
        <GlassCard>
          <div className="py-8 text-center">
            <FileText className="mx-auto mb-3 h-10 w-10 text-muted-foreground/50" />
            <p className="text-sm text-muted-foreground">暂无公告数据，点击右上角「刷新公告」拉取</p>
          </div>
        </GlassCard>
      ) : (
        <>
          {/* 按事件分类横排卡片（像新闻赛道卡片）*/}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {categories.map(([cat, items]) => (
              <CategoryCard key={cat} category={cat} items={items} />
            ))}
          </div>

          {/* 底部：按交易所查看入口 */}
          <div className="mt-6">
            <h3 className="mb-3 text-sm font-semibold text-muted-foreground">按交易所查看</h3>
            <div className="grid gap-3 sm:grid-cols-3">
              {groups.map((g) => {
                const hot = g.items.filter((it) => it.hot).length;
                return (
                  <Link key={g.key} to={`/announcements/${g.key}`}
                    className="glass flex items-center justify-between p-4 transition-transform hover:-translate-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ background: g.accent }} />
                      <span className="font-medium" style={{ color: g.accent }}>{g.name}</span>
                    </div>
                    <span className="text-xs text-muted-foreground">{g.total} 条 · 热点 {hot}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        </>
      )}
      <Disclaimer />
    </div>
  );
}
