"""
SCM Analyst — AI Powered by Llama 3.1
INSTALL: pip install nicegui pandas plotly ollama
OLLAMA:  ollama pull llama3.1
RUN:     python scm_agent.py   → browser opens automatically
"""

import asyncio, io, json, math, os, re, sys, threading, queue as _queue, webbrowser
import datetime, time, warnings
import pandas as pd
import plotly.graph_objects as go
from nicegui import ui, app

# ── suppress pandas/nicegui deprecation noise ──
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=DeprecationWarning)

try:
    import ollama as _ollama
    OLLAMA_OK = True
except ImportError:
    OLLAMA_OK = False

OLLAMA_MODEL = "llama3.1"
g_df = None
g_filename = ""

# ── PALETTE (Light theme) ────────────────────────────────────────────
BG   = "#f0f4f8"; SRF  = "#ffffff"; SRF2 = "#f7f9fc"; SRF3 = "#eef2f7"
BDR  = "#dde3ed"; ACC  = "#0969da"; ACC2 = "#6f42c1"; ACC3 = "#d4790a"
DGR  = "#d1242f"; TXT  = "#1c2433"; MUT  = "#6e7f96"

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body,.nicegui-content{{background:{BG}!important;color:{TXT};font-family:'Inter',sans-serif;height:100vh;overflow:hidden}}
::-webkit-scrollbar{{width:5px;height:5px}}
::-webkit-scrollbar-track{{background:{SRF2}}}
::-webkit-scrollbar-thumb{{background:{BDR};border-radius:3px}}
::-webkit-scrollbar-thumb:hover{{background:{MUT}}}

/* ── TOPBAR ── */
.topbar{{display:flex;align-items:center;justify-content:space-between;padding:0 22px;height:58px;background:{SRF};border-bottom:2px solid {BDR};flex-shrink:0;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
.logo-group{{display:flex;align-items:center;gap:11px}}
.logo-icon{{width:34px;height:34px;background:linear-gradient(135deg,{ACC},{ACC2});border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:16px;color:#fff;font-weight:900;flex-shrink:0;box-shadow:0 2px 8px rgba(9,105,218,.25)}}
.logo-main{{font-weight:800;font-size:1.08rem;letter-spacing:-.02em;color:{TXT}}}
.logo-accent{{color:{ACC}}}
.logo-badge{{background:rgba(111,66,193,.1);border:1px solid rgba(111,66,193,.25);border-radius:20px;padding:2px 10px;font-size:.62rem;font-family:'JetBrains Mono',monospace;color:{ACC2};letter-spacing:.05em;white-space:nowrap}}
.topbar-right{{display:flex;align-items:center;gap:12px}}
.status-area{{display:flex;align-items:center;gap:7px}}
.dot{{width:7px;height:7px;border-radius:50%;background:{BDR};transition:all .4s;flex-shrink:0;border:1px solid {MUT}}}
.dot.on{{background:#2da44e;box-shadow:0 0 0 3px rgba(45,164,78,.15);border-color:#2da44e}}
.status-lbl{{font-family:'JetBrains Mono',monospace;font-size:.7rem;color:{MUT}}}
.llm-badge{{display:flex;align-items:center;gap:5px;background:rgba(9,105,218,.07);border:1px solid rgba(9,105,218,.18);border-radius:20px;padding:3px 11px;font-family:'JetBrains Mono',monospace;font-size:.66rem;color:{ACC}}}
.llm-dot{{width:5px;height:5px;border-radius:50%;background:{BDR};border:1px solid {MUT}}}
.llm-dot.live{{background:#2da44e;box-shadow:0 0 0 2px rgba(45,164,78,.2);border-color:#2da44e;animation:pulse 1.4s infinite}}
.exit-btn{{display:flex;align-items:center;gap:6px;padding:6px 14px;background:rgba(209,36,47,.07);border:1px solid rgba(209,36,47,.2);border-radius:8px;color:{DGR};font-family:'Inter',sans-serif;font-size:.78rem;font-weight:600;cursor:pointer;transition:all .2s;white-space:nowrap}}
.exit-btn:hover{{background:rgba(209,36,47,.13);border-color:{DGR}}}

/* ── LAYOUT ── */
.body-wrap{{display:flex;flex:1;overflow:hidden;height:calc(100vh - 58px)}}

/* ── SIDEBAR ── */
.sidebar{{width:240px;background:{SRF};border-right:1px solid {BDR};display:flex;flex-direction:column;flex-shrink:0;overflow:hidden}}
.nav-section{{padding:14px 16px 5px;font-size:.6rem;letter-spacing:.14em;text-transform:uppercase;color:{MUT};font-family:'JetBrains Mono',monospace;font-weight:500}}
.nav-item{{display:flex;align-items:center;gap:10px;padding:9px 16px;cursor:pointer;font-size:.84rem;font-weight:500;color:{MUT};border-left:3px solid transparent;transition:all .15s;user-select:none}}
.nav-item:hover{{background:{SRF2};color:{TXT}}}
.nav-item.active{{background:rgba(9,105,218,.07);color:{ACC};border-left-color:{ACC};font-weight:600}}
.nav-icon{{width:18px;text-align:center;font-size:.9rem;flex-shrink:0}}
.sup-title{{font-size:.6rem;letter-spacing:.14em;text-transform:uppercase;color:{MUT};font-family:'JetBrains Mono',monospace;padding:14px 16px 6px;border-top:1px solid {BDR};flex-shrink:0}}
.sup-scroll{{flex:1;overflow-y:auto;padding:4px 0 10px}}

/* ── SUPPLIER CARDS ── */
.sup-card{{background:{SRF2};border:1px solid {BDR};border-radius:8px;padding:10px 12px;margin:0 10px 7px;transition:box-shadow .2s}}
.sup-card:hover{{box-shadow:0 2px 8px rgba(0,0,0,.08)}}
.sup-name{{font-size:.79rem;font-weight:600;color:{TXT};margin-bottom:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.sup-row{{display:flex;justify-content:space-between;font-size:.7rem;color:{MUT};font-family:'JetBrains Mono',monospace;margin-bottom:2px}}
.sup-row .v{{color:{TXT};font-weight:500}}
.perf-bar{{height:4px;background:{BDR};border-radius:2px;margin-top:7px;overflow:hidden}}
.perf-fill{{height:100%;border-radius:2px;background:linear-gradient(90deg,{ACC2},{ACC});transition:width .8s ease}}
.badge{{display:inline-block;padding:2px 8px;border-radius:12px;font-size:.61rem;font-family:'JetBrains Mono',monospace;font-weight:500}}
.badge-g{{background:#dafbe1;color:#1a7f37}}
.badge-w{{background:#fff8c5;color:#9a6700}}
.badge-b{{background:#ffebe9;color:{DGR}}}

/* ── MAIN ── */
.main-col{{flex:1;display:flex;flex-direction:column;overflow:hidden;background:{BG}}}
.tab-bar{{display:flex;gap:0;padding:0 20px;background:{SRF};border-bottom:1px solid {BDR};flex-shrink:0;overflow-x:auto;box-shadow:0 1px 3px rgba(0,0,0,.04)}}
.tab-btn{{padding:14px 18px;font-size:.81rem;font-weight:500;cursor:pointer;color:{MUT};border:none;border-bottom:2px solid transparent;background:transparent;font-family:'Inter',sans-serif;transition:all .15s;white-space:nowrap}}
.tab-btn:hover{{color:{TXT};background:{SRF2}}}
.tab-btn.active{{color:{ACC};border-bottom-color:{ACC};font-weight:600}}
.panel{{flex:1;display:flex;flex-direction:column;overflow:hidden}}
.panel-hidden{{display:none!important}}
.panel-scroll{{flex:1;overflow-y:auto;padding:22px 26px}}

/* ── LOAD DATA ── */
.upload-wrap{{flex:1;display:flex;align-items:center;justify-content:center;padding:40px}}
.dropzone{{border:2px dashed {BDR};border-radius:16px;padding:48px 44px;text-align:center;max-width:560px;width:100%;background:{SRF};transition:all .25s;box-shadow:0 4px 16px rgba(0,0,0,.06)}}
.dropzone:hover{{border-color:{ACC};box-shadow:0 4px 20px rgba(9,105,218,.1)}}
.dz-icon{{font-size:3rem;line-height:1;margin-bottom:16px}}
.dz-title{{font-size:1.35rem;font-weight:800;margin-bottom:10px;letter-spacing:-.02em;color:{TXT}}}
.dz-sub{{font-size:.84rem;color:{MUT};line-height:1.7;margin-bottom:8px}}
code{{background:{SRF2};border:1px solid {BDR};padding:2px 7px;border-radius:5px;font-family:'JetBrains Mono',monospace;color:{ACC2};font-size:.79rem}}
.divider-txt{{color:{MUT};font-size:.73rem;font-family:'JetBrains Mono',monospace;margin:18px 0 6px;text-align:center;letter-spacing:.05em}}

/* ── STAT CARDS ── */
.stats-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px}}
.stat-card{{background:{SRF};border:1px solid {BDR};border-radius:12px;padding:20px;position:relative;overflow:hidden;transition:box-shadow .2s,border-color .2s;box-shadow:0 1px 4px rgba(0,0,0,.05)}}
.stat-card:hover{{box-shadow:0 4px 16px rgba(0,0,0,.1);border-color:rgba(9,105,218,.3)}}
.stat-card::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,{ACC2},{ACC})}}
.stat-lbl{{font-size:.67rem;text-transform:uppercase;letter-spacing:.1em;color:{MUT};font-family:'JetBrains Mono',monospace;margin-bottom:8px;font-weight:500}}
.stat-val{{font-size:1.85rem;font-weight:800;color:{TXT};line-height:1}}
.stat-sub{{font-size:.71rem;color:{MUT};margin-top:6px;font-family:'JetBrains Mono',monospace}}
.stat-ico{{position:absolute;top:16px;right:16px;font-size:1.5rem;opacity:.15}}

/* ── QUICK QUERIES ── */
.qq-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px}}
.qq-card{{background:{SRF};border:1px solid {BDR};border-radius:12px;padding:16px 18px;transition:box-shadow .2s,border-color .2s;box-shadow:0 1px 4px rgba(0,0,0,.04)}}
.qq-card:hover{{box-shadow:0 4px 14px rgba(0,0,0,.09);border-color:rgba(9,105,218,.25)}}
.qq-q{{font-size:.8rem;font-weight:700;color:{ACC};margin-bottom:9px;display:flex;align-items:flex-start;gap:6px}}
.qq-a{{font-size:.84rem;color:{TXT};line-height:1.75}}

/* ── CHAT ── */
.chat-wrap{{flex:1;display:flex;flex-direction:column;overflow:hidden}}
.chat-scroll{{flex:1;overflow-y:auto;padding:20px 28px;display:flex;flex-direction:column;gap:16px;background:{BG}}}
.msg-ai{{display:flex;gap:10px;max-width:820px;animation:fadein .2s ease}}
.msg-user{{display:flex;flex-direction:row-reverse;gap:10px;max-width:820px;align-self:flex-end;animation:fadein .2s ease}}
.avatar{{width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:.75rem;font-weight:800;flex-shrink:0}}
.av-ai{{background:linear-gradient(135deg,{ACC2},{ACC});color:#fff}}
.av-usr{{background:{SRF3};color:{TXT};border:1px solid {BDR}}}
.bubble-ai{{background:{SRF};border:1px solid {BDR};border-radius:4px 12px 12px 12px;padding:12px 16px;font-size:.86rem;line-height:1.75;max-width:680px;color:{TXT};word-break:break-word;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
.bubble-usr{{background:linear-gradient(135deg,rgba(9,105,218,.1),rgba(9,105,218,.05));border:1px solid rgba(9,105,218,.2);border-radius:12px 4px 12px 12px;padding:12px 16px;font-size:.86rem;line-height:1.65;max-width:680px;color:{TXT}}}
.chat-input-bar{{padding:14px 24px;border-top:1px solid {BDR};background:{SRF};display:flex;gap:10px;align-items:flex-end;flex-shrink:0;box-shadow:0 -1px 4px rgba(0,0,0,.04)}}
.llm-status-bar{{padding:7px 28px;background:rgba(9,105,218,.04);border-bottom:1px solid rgba(9,105,218,.1);font-family:'JetBrains Mono',monospace;font-size:.67rem;color:{MUT};display:flex;align-items:center;gap:8px;flex-shrink:0}}

/* ── TYPING DOTS ── */
.typing{{display:flex;gap:5px;align-items:center;padding:2px 0}}
.dot-t{{width:7px;height:7px;border-radius:50%;background:{BDR};animation:bounce 1.3s infinite}}
.dot-t:nth-child(2){{animation-delay:.22s}}.dot-t:nth-child(3){{animation-delay:.44s}}

/* ── CONTROLS ── */
.ctrl-bar{{display:flex;gap:10px;padding:12px 24px;border-bottom:1px solid {BDR};background:{SRF};flex-shrink:0;flex-wrap:wrap;align-items:center;box-shadow:0 1px 3px rgba(0,0,0,.04)}}
.btn-accent{{padding:8px 20px;background:{ACC};color:#fff;border:none;border-radius:8px;font-family:'Inter',sans-serif;font-weight:700;font-size:.81rem;cursor:pointer;transition:all .15s;letter-spacing:.01em;box-shadow:0 2px 6px rgba(9,105,218,.25)}}
.btn-accent:hover{{background:#0860c8;box-shadow:0 3px 10px rgba(9,105,218,.35)}}
.empty-state{{flex:1;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:14px;color:{MUT};font-family:'JetBrains Mono',monospace;font-size:.88rem;background:{BG}}}
.empty-icon{{font-size:2.5rem;opacity:.2}}
.sec-header{{padding:14px 24px 10px;display:flex;align-items:center;justify-content:space-between;flex-shrink:0;border-bottom:1px solid {BDR};background:{SRF}}}
.sec-title{{font-size:.67rem;text-transform:uppercase;letter-spacing:.14em;color:{MUT};font-family:'JetBrains Mono',monospace;font-weight:500}}
.data-pill{{background:rgba(9,105,218,.08);border:1px solid rgba(9,105,218,.2);border-radius:20px;padding:3px 12px;font-family:'JetBrains Mono',monospace;font-size:.69rem;color:{ACC};font-weight:500}}
.no-data{{color:{MUT};font-family:'JetBrains Mono',monospace;font-size:.78rem;text-align:center;padding:24px 8px}}

/* ── MODAL ── */
.modal-overlay{{position:fixed;inset:0;background:rgba(0,0,0,.4);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;z-index:9999}}
.modal-box{{background:{SRF};border:1px solid {BDR};border-radius:16px;padding:28px 32px;max-width:380px;width:90%;text-align:center;box-shadow:0 16px 40px rgba(0,0,0,.15)}}
.modal-title{{font-size:1.05rem;font-weight:800;color:{TXT};margin-bottom:8px}}
.modal-sub{{font-size:.84rem;color:{MUT};line-height:1.65;margin-bottom:22px}}
.modal-btns{{display:flex;gap:10px;justify-content:center}}

@keyframes fadein{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes bounce{{0%,60%,100%{{transform:translateY(0);opacity:.3}}30%{{transform:translateY(-6px);opacity:1}}}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}
"""

# ── DATA HELPERS ──────────────────────────────────────────────────────
def fmt(n):
    if n is None: return "N/A"
    try: n=float(n)
    except: return "N/A"
    if math.isnan(n): return "N/A"
    if abs(n)>=1e6: return f"{n/1e6:.2f}M"
    if abs(n)>=1e3: return f"{n/1e3:.1f}K"
    return f"{n:.2f}"

def pct(v,t): return f"{(v/t*100):.1f}%" if t else "0%"
def fpct(n):
    try: return f"{float(n):.1f}%"
    except: return "N/A"
def col_key(df,name):
    for c in df.columns:
        if name.lower() in c.lower(): return c
    return ""
def num_cols(df): return list(df.select_dtypes(include="number").columns)
def cat_cols(df): return list(df.select_dtypes(include="object").columns)
def safe_corr(df,a,b):
    try: return float(pd.to_numeric(df[a],errors="coerce").corr(pd.to_numeric(df[b],errors="coerce")))
    except: return 0.0
def ns(df,c): return pd.to_numeric(df[c],errors="coerce").dropna() if c else pd.Series([],dtype=float)

def build_stats(df):
    sk=col_key(df,"sales");pk=col_key(df,"profit");dk=col_key(df,"discount")
    qk=col_key(df,"quantity") or col_key(df,"qty")
    sales=ns(df,sk);profit=ns(df,pk);disc=ns(df,dk);qty=ns(df,qk)
    cards=[]
    if len(sales):
        cards+=[{"ico":"💰","lbl":"Total Sales","val":f"${fmt(sales.sum())}","sub":"Sum of all transactions"},
                {"ico":"📈","lbl":"Avg Order Value","val":f"${fmt(sales.mean())}","sub":"Mean per transaction"}]
    if len(profit):
        m=profit.sum()/sales.sum()*100 if len(sales) and sales.sum() else None
        loss=int((profit<0).sum())
        cards+=[{"ico":"✦","lbl":"Total Profit","val":f"${fmt(profit.sum())}","sub":f"Margin: {fpct(m)}" if m is not None else ""},
                {"ico":"⚠","lbl":"Loss-Making Orders","val":f"{loss:,}","sub":pct(loss,len(df))+" of all orders"}]
    if len(disc):
        d=float(disc.mean());dv=d*100 if d<=1 else d
        cards.append({"ico":"⬁","lbl":"Avg Discount","val":fpct(dv),"sub":"Across all orders"})
    if len(qty):
        cards.append({"ico":"📦","lbl":"Units Sold","val":fmt(qty.sum()),"sub":"Total quantity"})
    if sk and dk:
        r=safe_corr(df,dk,sk)
        lbl=("Strong " if abs(r)>.5 else "Moderate " if abs(r)>.25 else "Weak ")+("neg." if r<0 else "pos.")
        cards.append({"ico":"⬡","lbl":"Discount ↔ Sales","val":f"{r:.3f}","sub":lbl})
    cards.append({"ico":"🗂","lbl":"Total Records","val":f"{len(df):,}","sub":f"{len(df.columns)} columns"})
    return cards

def build_queries(df):
    qs=[];sk=col_key(df,"sales");pk=col_key(df,"profit");dk=col_key(df,"discount")
    ck=col_key(df,"category") or col_key(df,"segment") or col_key(df,"product")
    rk=col_key(df,"region") or col_key(df,"state")
    supk=col_key(df,"supplier") or col_key(df,"vendor") or col_key(df,"ship")
    qk=col_key(df,"quantity") or col_key(df,"qty")
    if dk and sk:
        r=safe_corr(df,dk,sk)
        s="strong" if abs(r)>.5 else "moderate" if abs(r)>.25 else "weak"
        d="positive" if r>0 else "negative"
        msg=("Higher discounts → lower revenue. Possible over-discounting." if r<-0.1 else
             "Higher discounts → higher sales volume. Discounting drives conversions." if r>.1 else
             "Discount has minimal linear impact on sales.")
        qs.append({"q":"Relationship between Discount and Sales?","a":f"<b>{s} {d} correlation</b> (r={r:.3f}). {msg}"})
    if ck and sk:
        grp=df.groupby(ck)[sk].sum().sort_values(ascending=False).head(3);total=float(df[sk].sum())
        rows="".join([f'<b>{i+1}. {k}</b> — ${fmt(v)} <span style="background:rgba(0,229,160,.15);color:{ACC};padding:1px 6px;border-radius:20px;font-size:.73rem">{pct(v,total)}</span><br>' for i,(k,v) in enumerate(grp.items())])
        qs.append({"q":f"Which {ck} drives the most sales?","a":rows})
    if sk and pk:
        s=float(df[sk].sum());p=float(df[pk].sum());m=p/s*100 if s else 0;lr=int((df[pk]<0).sum())
        qs.append({"q":"What is the overall profit margin?","a":f"Margin: <b>{m:.1f}%</b> (Profit: ${fmt(p)} / Sales: ${fmt(s)}). <b>{lr}</b> loss-making orders ({pct(lr,len(df))})."})
    if dk and pk:
        r=safe_corr(df,dk,pk)
        hi=df[pd.to_numeric(df[dk],errors="coerce")>0.3];lo=df[pd.to_numeric(df[dk],errors="coerce")<=0.1]
        hi_a=float(hi[pk].mean()) if len(hi) else None;lo_a=float(lo[pk].mean()) if len(lo) else None
        tip=" High discounts strongly erode margins." if r<-0.2 else ""
        ans=f"Discount–Profit correlation: <b>r={r:.3f}</b>.<br>"
        if hi_a is not None: ans+=f">30% discount → avg profit <b>${fmt(hi_a)}</b>"
        if lo_a is not None: ans+=f" vs <b>${fmt(lo_a)}</b> for ≤10% discount.{tip}"
        qs.append({"q":"How does discount level affect profit?","a":ans})
    if rk and sk:
        grp=df.groupby(rk)[sk].sum().sort_values(ascending=False).head(5)
        qs.append({"q":f"Which {rk} has highest sales?","a":" · ".join([f"<b>{k}</b>: ${fmt(v)}" for k,v in grp.items()])})
    if qk:
        v=pd.to_numeric(df[qk],errors="coerce").dropna()
        qs.append({"q":"Average order quantity?","a":f"Avg: <b>{v.mean():.1f} units/order</b> · Total: <b>{fmt(v.sum())} units</b> across {len(df)} orders."})
    if supk and sk:
        grp=df.groupby(supk)[sk].sum().sort_values(ascending=False).head(3)
        qs.append({"q":f"Top {supk}s by revenue","a":"".join([f"<b>{i+1}. {k}</b>: ${fmt(v)}<br>" for i,(k,v) in enumerate(grp.items())])})
    if ck and pk:
        grp=df.groupby(ck)[pk].sum().sort_values().head(3)
        def ltag(v): return f'<span style="background:rgba(255,71,87,.12);color:{DGR};padding:1px 6px;border-radius:20px;font-size:.73rem">Loss</span>' if v<0 else ""
        qs.append({"q":f"Worst {ck} by profitability?","a":"".join([f"<b>{k}</b>: ${fmt(v)} {ltag(v)}<br>" for k,v in grp.items()])})
    done={col_key(df,"sales"),col_key(df,"profit"),col_key(df,"discount"),qk}
    for key in [c for c in num_cols(df) if c not in done][:2]:
        v=pd.to_numeric(df[key],errors="coerce").dropna()
        if len(v): qs.append({"q":f"Summary stats: {key}","a":f"Min: <b>{fmt(v.min())}</b> · Max: <b>{fmt(v.max())}</b> · Avg: <b>{fmt(v.mean())}</b> · Sum: <b>{fmt(v.sum())}</b>"})
    return qs

def build_suppliers(df):
    supk=col_key(df,"supplier") or col_key(df,"vendor") or col_key(df,"ship mode") or col_key(df,"ship")
    sk=col_key(df,"sales");pk=col_key(df,"profit")
    if not supk: return []
    total=float(df[sk].sum()) if sk else 1
    out=[]
    for name,rows in df.groupby(supk):
        s=float(pd.to_numeric(rows[sk],errors="coerce").sum()) if sk else len(rows)
        p=float(pd.to_numeric(rows[pk],errors="coerce").sum()) if pk else None
        m=(p/s*100) if p is not None and s else None
        score=min(100,max(0,40+(m or 0)+100*s/max(total,1)*0.3))
        out.append({"name":str(name),"orders":len(rows),"sales":s,"profit":p,"margin":m,"score":score})
    out.sort(key=lambda x:x["sales"],reverse=True)
    return out[:8]

def run_forecast(df,col):
    vals=pd.to_numeric(df[col],errors="coerce").dropna().tolist()
    if len(vals)<5: return None,"Need at least 5 data points"
    ps=max(1,len(vals)//20)
    periods=[sum(vals[i:i+ps])/len(vals[i:i+ps]) for i in range(0,len(vals),ps)]
    win=min(5,max(1,len(periods)//2));ma=sum(periods[-win:])/win
    trend=(periods[-1]-periods[0])/max(len(periods),1)
    fn=min(6,max(1,int(len(periods)*0.3)))
    future=[ma+trend*(i+1) for i in range(fn)]
    return {"periods":periods,"future":future,"trend":trend,"current":sum(vals)/len(vals)},None

PLY=dict(paper_bgcolor=SRF2,plot_bgcolor=SRF,
         font=dict(family="JetBrains Mono,monospace",color=TXT,size=11),
         margin=dict(l=44,r=20,t=40,b=44),
         xaxis=dict(gridcolor=BDR,tickcolor=MUT,linecolor=BDR,zeroline=False,showgrid=True),
         yaxis=dict(gridcolor=BDR,tickcolor=MUT,linecolor=BDR,zeroline=False,showgrid=True),
         legend=dict(bgcolor="rgba(255,255,255,.8)",font=dict(color=TXT)))
def hsl(n): return [f"hsl({(160+i*20)%360},65%,55%)" for i in range(n)]

def build_ctx(df):
    nc=num_cols(df);cc=cat_cols(df)
    stats={c:{"sum":round(float(pd.to_numeric(df[c],errors="coerce").sum()),2),
              "avg":round(float(pd.to_numeric(df[c],errors="coerce").mean()),2),
              "min":round(float(pd.to_numeric(df[c],errors="coerce").min()),2),
              "max":round(float(pd.to_numeric(df[c],errors="coerce").max()),2)} for c in nc}
    cats={c:df[c].dropna().unique()[:8].tolist() for c in cc[:5]}
    rows=df.head(3).to_dict(orient="records")
    return (f"DATASET: {len(df)} rows × {len(df.columns)} columns\nColumns: {', '.join(df.columns)}\n\n"
            f"NUMERIC STATS:\n{json.dumps(stats,indent=2)}\nCATEGORY SAMPLES:\n{json.dumps(cats,indent=2,default=str)}\n"
            f"FIRST 3 ROWS:\n{json.dumps(rows,indent=2,default=str)}")

# ── OLLAMA THREAD WORKER ──────────────────────────────────────────────
def _ollama_worker(messages, token_q):
    if not OLLAMA_OK:
        token_q.put("⚠ **Ollama not installed.**\nRun: `pip install ollama`")
        token_q.put(None); return
    try:
        stream=_ollama.chat(model=OLLAMA_MODEL,messages=messages,stream=True)
        for chunk in stream:
            # support both ollama SDK >=0.2 (object) and older (dict)
            if hasattr(chunk, 'message'):
                tok = chunk.message.content or ''
            else:
                tok = chunk.get('message', {}).get('content', '')
            if tok: token_q.put(tok)
    except Exception as e:
        token_q.put(f"\n\n⚠ **Ollama error:** {e}\n\n"
                    f"Fix:\n1. Run `ollama serve` in a terminal\n"
                    f"2. Run `ollama pull {OLLAMA_MODEL}`\n"
                    f"3. Check OLLAMA_MODEL in scm_agent.py")
    finally:
        token_q.put(None)

def md2html(text):
    text=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',text)
    text=re.sub(r'\*(.*?)\*',r'<i>\1</i>',text)
    text=re.sub(r'`(.*?)`',r'<code>\1</code>',text)
    lines=text.split("\n");out=[]
    for line in lines:
        out.append(f"<div style='margin:.1em 0 .1em 1em'>{line}</div>" if re.match(r'^\d+\.\s',line) else line)
    return "<br>".join(out)

# ── UI COMPONENTS ──────────────────────────────────────────────────────
def stat_card(ico,lbl,val,sub=""):
    with ui.element("div").classes("stat-card"):
        ui.html(f'<span class="stat-ico">{ico}</span>'
                f'<div class="stat-lbl">{lbl}</div>'
                f'<div class="stat-val">{val}</div>'
                +(f'<div class="stat-sub">{sub}</div>' if sub else ""))

def qq_card(q,a):
    with ui.element("div").classes("qq-card"):
        ui.html(f'<div class="qq-q"><span style="color:{ACC2};font-size:1rem">◈</span>&nbsp;{q}</div>'
                f'<div class="qq-a">{a}</div>')

def sup_card(s):
    m=s["margin"];sc=int(s["score"])
    bc,bt=(("badge-g","High Margin") if m is not None and m>10 else
           ("badge-w","Low Margin") if m is not None and m>0 else
           ("badge-b","Loss") if m is not None else ("badge-w","N/A"))
    name=str(s["name"]);short=name[:26]+("…" if len(name)>26 else "")
    ui.html(f'<div class="sup-card"><div class="sup-name" title="{name}">{short}</div>'
            f'<div class="sup-row"><span>Orders</span><span class="v">{s["orders"]}</span></div>'
            +(f'<div class="sup-row"><span>Sales</span><span class="v">${fmt(s["sales"])}</span></div>' if s["sales"] else "")
            +(f'<div class="sup-row"><span>Margin</span><span class="v">{m:.1f}%</span></div>' if m is not None else "")
            +f'<div style="display:flex;align-items:center;justify-content:space-between;margin-top:7px">'
             f'<span class="badge {bc}">{bt}</span>'
             f'<span style="font-family:\'DM Mono\',monospace;font-size:.66rem;color:{MUT}">{sc}/100</span></div>'
             f'<div class="perf-bar"><div class="perf-fill" style="width:{sc}%"></div></div></div>')

# ── MAIN PAGE ──────────────────────────────────────────────────────────
@ui.page("/")
def page():
    global g_df, g_filename
    ui.add_head_html(f'<style>{CSS}</style>')

    R=dict(dot=None,lbl=None,llm_dot=None,llm_lbl=None,
           nav={},tbtn={},panels={},
           sup_scroll=None,stats_grid=None,stats_pill=None,qq_grid=None,
           chat_scroll=None,chat_input=None,send_btn=None,chat_history=[],
           x_sel=None,y_sel=None,ct_sel=None,exp_area=None,fc_sel=None,fc_area=None,
           exit_modal=None)

    # ── tab switch ──
    def show_tab(tid):
        for k,el in R["nav"].items():  el.classes(replace=f"nav-item {'active' if k==tid else ''}")
        for k,el in R["tbtn"].items(): el.classes(replace=f"tab-btn {'active' if k==tid else ''}")
        for k,el in R["panels"].items():
            if k==tid: el.classes(remove="panel-hidden")
            else: el.classes(add="panel-hidden")

    # ── refresh ──
    def refresh_all(df):
        g=R["stats_grid"]
        if g:
            g.clear()
            with g:
                for c in build_stats(df): stat_card(c["ico"],c["lbl"],c["val"],c["sub"])
        if R["stats_pill"]:
            R["stats_pill"].set_content(f'<span class="data-pill">{len(df)} rows · {len(df.columns)} cols</span>')
        qq=R["qq_grid"]
        if qq:
            qq.clear()
            with qq:
                qs=build_queries(df)
                for q in qs: qq_card(q["q"],q["a"])
                if not qs: ui.html('<div class="no-data">No recognizable SCM columns found.</div>')
        sup=R["sup_scroll"]
        if sup:
            sup.clear()
            with sup:
                sups=build_suppliers(df)
                if sups:
                    for s in sups: sup_card(s)
                else: ui.html('<div class="no-data">No supplier/vendor column found</div>')
        all_c=list(df.columns);nc=num_cols(df)
        for sel,opts in [(R["x_sel"],all_c),(R["y_sel"],nc),(R["fc_sel"],nc)]:
            if sel and opts: sel.options=opts;sel.value=opts[0]

    # ── data loader ──
    def _load_df(raw_bytes, filename):
        global g_df, g_filename
        # Try encodings in order — covers UTF-8, Excel Latin, Windows CP1252, etc.
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1", "utf-16"]
        df = None
        last_err = None
        for enc in encodings:
            try:
                df = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc, on_bad_lines="skip")
                break
            except Exception as e:
                last_err = e
                continue
        if df is None:
            raise ValueError(f"Could not parse CSV (tried {encodings}). Last error: {last_err}")
        g_df=df;g_filename=filename
        R["chat_history"]=[]
        if R["dot"]:     R["dot"].classes(add="on")
        if R["lbl"]:     R["lbl"].set_text(f"{filename}  ·  {len(df)} rows")
        if R["send_btn"]: R["send_btn"].enable()
        if R["llm_lbl"]: R["llm_lbl"].set_text("Ready — dataset loaded")
        refresh_all(df)
        prev=", ".join(list(df.columns)[:8])+("…" if len(df.columns)>8 else "")
        with R["chat_scroll"]:
            with ui.element("div").classes("msg-ai"):
                ui.html('<div class="avatar av-ai">⬡</div>')
                ui.html(f'<div class="bubble-ai">'
                        f'<b>Dataset loaded!</b> {len(df)} rows × {len(df.columns)} columns<br>'
                        f'<span style="color:{MUT};font-size:.82rem">Columns: {prev}</span><br><br>'
                        f'I\'m <b>Llama 3.1</b>, your supply chain AI. Ask me anything — '
                        f'profit analysis, discount impact, top products, supplier performance, '
                        f'demand forecasts, and more. I have full access to your dataset.'
                        f'</div>')
        ui.run_javascript("var c=document.querySelector('.chat-scroll');if(c)c.scrollTop=c.scrollHeight;")
        ui.notify(f"✓ {len(df)} rows × {len(df.columns)} cols loaded",position="bottom-right",type="positive")
        show_tab("chat")

    # ── upload handler ──
    async def handle_upload(e):
        try:
            raw=None
            if hasattr(e,"content") and e.content is not None:
                c=e.content
                if hasattr(c,"read"):
                    if hasattr(c,"seek"): c.seek(0)
                    raw=c.read()
                elif isinstance(c,(bytes,bytearray)): raw=bytes(c)
            if raw is None and hasattr(e,"files") and e.files:
                f0=e.files[0]
                if isinstance(f0,dict): raw=f0.get("content") or f0.get("data") or b""
                elif hasattr(f0,"read"):
                    if hasattr(f0,"seek"): f0.seek(0)
                    raw=f0.read()
            if raw is None:
                for v in vars(e).values():
                    if hasattr(v,"read"):
                        try:
                            if hasattr(v,"seek"): v.seek(0)
                            raw=v.read(); break
                        except: pass
            if not raw: raise ValueError(f"Cannot read file. Event keys: {list(vars(e).keys())}")
            fn=getattr(e,"name","upload.csv") or "upload.csv"
            _load_df(raw,fn)
        except Exception as ex:
            import traceback; traceback.print_exc()
            ui.notify(f"Upload error: {ex}",position="bottom-right",type="negative",timeout=8000)

    # ── path loader ──
    def load_from_path(path_inp):
        path=(path_inp.value or "").strip().strip('"').strip("'")
        if not path: ui.notify("Enter a file path",type="warning",position="bottom-right"); return
        if not os.path.exists(path): ui.notify(f"File not found: {path}",type="negative",position="bottom-right"); return
        try:
            with open(path, "rb") as f: raw = f.read()
            _load_df(raw, os.path.basename(path))
        except Exception as ex:
            ui.notify(f"Error: {ex}",type="negative",position="bottom-right")

    # ════════════════════════════════════════════════════════════════
    #  AI CHAT — timer-based streaming (no async/await after UI creation)
    # ════════════════════════════════════════════════════════════════
    def send_message():
        inp=R["chat_input"]
        if not inp: return
        msg=(inp.value or "").strip()
        if not msg: return
        inp.value=""
        if R["send_btn"]: R["send_btn"].disable()

        # User bubble
        with R["chat_scroll"]:
            with ui.element("div").classes("msg-user"):
                ui.html(f'<div class="bubble-usr">{msg}</div>')
                ui.html('<div class="avatar av-usr">You</div>')

        # Update LLM status
        if R["llm_dot"]: R["llm_dot"].classes(add="live")
        if R["llm_lbl"]: R["llm_lbl"].set_text(f"Llama 3.1 thinking…")

        # Ollama messages
        system=("You are SCM Analyst powered by Llama 3.1, an expert supply chain AI analyst. "
                "Give concise, actionable, data-driven insights. Use **bold** for key numbers and findings. "
                "Use numbered lists for rankings. Answer in under 300 words unless asked for more.\n\n"
                +(f"Live dataset context:\n{build_ctx(g_df)}" if g_df is not None
                  else "No dataset loaded. Ask the user to load a CSV file first."))
        messages=[{"role":"system","content":system}]
        for h in R["chat_history"][-8:]: messages.append(h)
        messages.append({"role":"user","content":msg})

        # Create streaming bubble
        bubble_el=None
        with R["chat_scroll"]:
            with ui.element("div").classes("msg-ai"):
                ui.html('<div class="avatar av-ai">⬡</div>')
                bubble_el=ui.html(
                    '<div class="bubble-ai">'
                    '<div class="typing"><div class="dot-t"></div>'
                    '<div class="dot-t"></div><div class="dot-t"></div></div>'
                    '</div>')
        ui.run_javascript("var c=document.querySelector('.chat-scroll');if(c)c.scrollTop=c.scrollHeight;")

        # Start Ollama in background thread
        token_q=_queue.Queue()
        threading.Thread(target=_ollama_worker,args=(messages,token_q),daemon=True).start()

        full=[""]; done=[False]

        def poll():
            if done[0]: return
            changed=False
            while True:
                try: tok=token_q.get_nowait()
                except _queue.Empty: break
                if tok is None:
                    # Stream finished
                    if bubble_el:
                        bubble_el.set_content(f'<div class="bubble-ai">{md2html(full[0])}</div>')
                    ui.run_javascript("var c=document.querySelector('.chat-scroll');if(c)c.scrollTop=c.scrollHeight;")
                    R["chat_history"].append({"role":"user","content":msg})
                    R["chat_history"].append({"role":"assistant","content":full[0]})
                    if R["send_btn"]: R["send_btn"].enable()
                    if R["llm_dot"]: R["llm_dot"].classes(remove="live")
                    if R["llm_lbl"]: R["llm_lbl"].set_text(f"Llama 3.1 · last reply {len(full[0].split())} words")
                    done[0]=True
                    timer.cancel()
                    return
                full[0]+=tok; changed=True
            if changed and bubble_el:
                bubble_el.set_content(
                    f'<div class="bubble-ai">{md2html(full[0])}'
                    f'<span style="color:{ACC};opacity:.6">▌</span></div>')
                ui.run_javascript("var c=document.querySelector('.chat-scroll');if(c)c.scrollTop=c.scrollHeight;")

        timer=ui.timer(0.05,poll)

    # ── exit modal ──
    def show_exit_modal():
        modal=R["exit_modal"]
        if modal: modal.classes(remove="panel-hidden")

    def hide_exit_modal():
        modal=R["exit_modal"]
        if modal: modal.classes(add="panel-hidden")

    def confirm_exit():
        ui.notify("Shutting down SCM Analtst…",position="bottom-right",type="warning")
        ui.timer(0.8, lambda: os._exit(0), once=True)

    # ── explorer ──
    def do_plot():
        if g_df is None: return
        area=R["exp_area"]; area.clear()
        xk=R["x_sel"].value if R["x_sel"] else ""
        yk=R["y_sel"].value if R["y_sel"] else ""
        ct=R["ct_sel"].value if R["ct_sel"] else "bar"
        if not xk or not yk:
            with area: ui.html('<div class="no-data">Select both X and Y columns first.</div>')
            return
        df = g_df
        with area:
            try:
                x_is_datetime = pd.api.types.is_datetime64_any_dtype(df[xk])
                x_is_num      = pd.api.types.is_numeric_dtype(df[xk]) and not x_is_datetime

                if x_is_num:
                    # numeric vs numeric → scatter
                    samp = df[[xk, yk]].dropna().sample(min(300, len(df)), random_state=42)
                    fig  = go.Figure(go.Scatter(
                        x=samp[xk].tolist(), y=samp[yk].tolist(),
                        mode="markers", marker=dict(color=ACC, opacity=.6, size=5)))
                    fig.update_layout(**PLY, title=f"{yk} vs {xk}")

                elif x_is_datetime:
                    # datetime X → aggregate by day, line or bar
                    tmp = df[[xk, yk]].dropna().copy()
                    tmp["_d"] = tmp[xk].dt.strftime("%Y-%m-%d")
                    grp = tmp.groupby("_d")[yk].sum().reset_index().sort_values("_d")
                    xv = grp["_d"].tolist();  yv = grp[yk].tolist()
                    if ct == "bar":
                        fig = go.Figure(go.Bar(x=xv, y=yv, marker_color=ACC))
                    else:
                        fig = go.Figure(go.Scatter(x=xv, y=yv, mode="lines+markers",
                                                   line=dict(color=ACC, width=2)))
                    fig.update_layout(**PLY, title=f"{yk} over time ({xk})")

                else:
                    # categorical X → top-20 groupby
                    tmp = df[[xk, yk]].dropna().copy()
                    tmp[xk] = tmp[xk].astype(str)
                    grp  = tmp.groupby(xk)[yk].sum().sort_values(ascending=False).head(20)
                    cols = hsl(len(grp))
                    xv   = [str(v) for v in grp.index.tolist()]
                    yv   = grp.values.tolist()
                    if ct == "line":
                        fig = go.Figure(go.Scatter(x=xv, y=yv, mode="lines+markers",
                                                   line=dict(color=ACC, width=2)))
                    elif ct == "scatter":
                        fig = go.Figure(go.Scatter(x=xv, y=yv, mode="markers",
                                                   marker=dict(color=cols, size=8)))
                    else:
                        fig = go.Figure(go.Bar(x=xv, y=yv, marker=dict(color=cols)))
                    fig.update_layout(**PLY, title=f"{yk} by {xk}")

                ui.plotly(fig).classes("w-full").style("min-height:440px")

            except Exception as ex:
                import traceback; traceback.print_exc()
                ui.html(f'<div class="no-data">Plot error: {ex}</div>')

    # ── forecast ──
    def do_forecast():
        if g_df is None: return
        area=R["fc_area"];area.clear()
        col=R["fc_sel"].value if R["fc_sel"] else ""
        if not col: ui.notify("Select a metric first",type="warning",position="bottom-right"); return
        res,err=run_forecast(g_df,col)
        if err: ui.notify(err,type="negative",position="bottom-right"); return
        with area:
            with ui.element("div").style("display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-bottom:20px"):
                stat_card("📊","Current Average",f"${fmt(res['current'])}")
                tc=ACC if res["trend"]>=0 else DGR
                with ui.element("div").classes("stat-card"):
                    ui.html(f'<div class="stat-lbl">Trend Direction</div>'
                            f'<div class="stat-val" style="color:{tc}">{"↑" if res["trend"]>=0 else "↓"} {abs(res["trend"]):.2f}</div>'
                            f'<div class="stat-sub">{"Upward" if res["trend"]>=0 else "Downward"} trend per period</div>')
                stat_card("🔮","Next Period Estimate",f"${fmt(res['future'][0])}")
            p=res["periods"];f=res["future"]
            lbl=[f"P{i+1}" for i in range(len(p))]+[f"F{i+1}" for i in range(len(f))]
            act=p+[None]*len(f);fct=[None]*(len(p)-1)+[p[-1]]+f
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=lbl,y=act,name="Historical",line=dict(color=ACC,width=2.5),fill="tozeroy",fillcolor="rgba(0,229,160,.08)"))
            fig.add_trace(go.Scatter(x=lbl,y=fct,name="Forecast",line=dict(color=ACC3,width=2.5,dash="dash"),fill="tozeroy",fillcolor="rgba(245,166,35,.08)"))
            fig.update_layout(**PLY,title=f"Moving Average Forecast — {col}")
            ui.plotly(fig).classes("w-full").style("height:420px")

    # ════════════════════════════════════════════════════════════════
    #  BUILD UI
    # ════════════════════════════════════════════════════════════════
    TABS=[("upload","⬆","Load Data"),("chat","◎","AI Chat"),
          ("stats","◈","Quick Stats"),("queries","◻","Quick Queries"),
          ("explorer","◑","Data Explorer"),("forecast","◫","Forecasting")]

    with ui.element("div").style(f"display:flex;flex-direction:column;height:100vh;overflow:hidden;background:{BG}"):

        # ── TOPBAR ──
        with ui.element("div").classes("topbar"):
            # Left: logo + badge
            with ui.element("div").classes("logo-group"):
                ui.html('<div class="logo-icon">⬡</div>')
                with ui.element("div").style("display:flex;flex-direction:column;gap:1px"):
                    ui.html(f'<span class="logo-main">SCM <span class="logo-accent">Analyst</span></span>')
                    ui.html('<span class="logo-badge">AI Powered by Llama 3.1</span>')
            # Right: LLM status + dataset status + exit
            with ui.element("div").classes("topbar-right"):
                # LLM live indicator
                with ui.element("div").classes("llm-badge"):
                    R["llm_dot"]=ui.element("div").classes("llm-dot")
                    R["llm_lbl"]=ui.label("Llama 3.1 · idle").style(f"font-family:'DM Mono',monospace;font-size:.66rem;color:{MUT}")
                # Dataset status
                with ui.element("div").classes("status-area"):
                    R["dot"]=ui.element("div").classes("dot")
                    R["lbl"]=ui.label("No data loaded").classes("status-lbl")
                # Exit button
                with ui.element("div").classes("exit-btn").on("click",show_exit_modal):
                    ui.html('<span style="font-size:.9rem">⏻</span>')
                    ui.label("Exit")

        # ── BODY ──
        with ui.element("div").classes("body-wrap"):

            # SIDEBAR
            with ui.element("div").classes("sidebar"):
                ui.html('<div class="nav-section">Navigation</div>')
                for tid,icon,label in TABS:
                    with ui.element("div").classes(f"nav-item {'active' if tid=='upload' else ''}") as nav_el:
                        nav_el.on("click",lambda t=tid:show_tab(t))
                        ui.html(f'<span class="nav-icon">{icon}</span>')
                        ui.label(label)
                    R["nav"][tid]=nav_el
                ui.html('<div class="sup-title">Supplier Performance</div>')
                with ui.element("div").classes("sup-scroll") as ss:
                    R["sup_scroll"]=ss
                    ui.html('<div class="no-data">Load data to populate</div>')

            # MAIN COLUMN
            with ui.element("div").classes("main-col"):

                # Tab bar
                with ui.element("div").classes("tab-bar"):
                    for tid,_,label in TABS:
                        btn=ui.element("button").classes(f"tab-btn {'active' if tid=='upload' else ''}")
                        btn.on("click",lambda t=tid:show_tab(t))
                        with btn: ui.label(label)
                        R["tbtn"][tid]=btn

                # ── LOAD DATA ──
                with ui.element("div").classes("panel") as p:
                    R["panels"]["upload"]=p
                    with ui.element("div").classes("upload-wrap"):
                        with ui.element("div").classes("dropzone"):
                            ui.html('<div class="dz-icon">📂</div>')
                            ui.html('<div class="dz-title">Load your SCM dataset</div>')
                            ui.html('<div class="dz-sub">Supports any CSV with columns like<br>'
                                    '<code>Sales</code> <code>Profit</code> <code>Discount</code> '
                                    '<code>Supplier</code> <code>Category</code> <code>Region</code></div>')
                            # ── Path input (primary — works 100%) ──
                            ui.html('<div class="divider-txt">── Paste the full path to your CSV file ──</div>')
                            with ui.element("div").style("display:flex;gap:8px;margin-top:6px;width:100%"):
                                path_inp=ui.input(
                                    placeholder=r"C:\Users\you\SCM_MASTER.csv"
                                ).style(
                                    f"flex:1;background:{SRF2};border:1px solid {BDR};border-radius:8px;"
                                    f"color:{TXT};font-family:'DM Mono',monospace;font-size:.82rem;"
                                    "padding:9px 13px;outline:none"
                                ).props("outlined dense")
                                ui.button("Load",on_click=lambda: load_from_path(path_inp)).style(
                                    f"padding:9px 20px;background:{ACC2};color:#fff;border:none;"
                                    "border-radius:8px;font-family:'Syne',sans-serif;font-weight:700;"
                                    "font-size:.82rem;cursor:pointer;white-space:nowrap;flex-shrink:0")

                # ── AI CHAT ──
                with ui.element("div").classes("panel panel-hidden chat-wrap") as p:
                    R["panels"]["chat"]=p
                    # LLM status bar inside chat
                    with ui.element("div").classes("llm-status-bar"):
                        ui.html(f'<span style="color:{ACC2};font-size:.8rem">⬡</span>')
                        ui.html(f'<span style="color:{ACC2};font-weight:700">Llama 3.1</span>')
                        ui.html(f'<span style="color:{BDR}">│</span>')
                        ui.html(f'<span>Powered by Ollama · running locally on your machine · no data sent to cloud</span>')
                    with ui.element("div").classes("chat-scroll") as cs:
                        R["chat_scroll"]=cs
                        with ui.element("div").classes("msg-ai"):
                            ui.html('<div class="avatar av-ai">⬡</div>')
                            ui.html(f'<div class="bubble-ai">'
                                    f'Hello! I\'m <b>Llama 3.1</b>, your local supply chain AI analyst.<br><br>'
                                    f'Load a CSV dataset first, then ask me anything:<br>'
                                    f'<span style="color:{MUT}">• Which products are most profitable?<br>'
                                    f'• How does discounting affect margins?<br>'
                                    f'• Who are the top-performing suppliers?<br>'
                                    f'• What\'s the demand trend for next quarter?</span><br><br>'
                                    f'<span style="color:{ACC};font-size:.8rem;font-family:\'DM Mono\',monospace">🔒 All processing is local — Llama 3.1 runs on your machine via Ollama</span>'
                                    f'</div>')
                    with ui.element("div").classes("chat-input-bar"):
                        ci=ui.textarea(placeholder="Ask Llama 3.1 anything about your supply chain…"
                        ).props("outlined autogrow rows=1"
                        ).style(f"flex:1;background:{SRF2};border:1px solid {BDR};border-radius:10px;"
                                f"color:{TXT};font-family:'Syne',sans-serif;font-size:.87rem;resize:none;outline:none")
                        ci.on("keydown.enter.prevent",lambda: send_message())
                        R["chat_input"]=ci
                        sb=ui.button("▶",on_click=send_message
                        ).props("flat").style(
                            f"width:44px;height:44px;min-width:44px;background:{ACC};color:#000;"
                            "border:none;border-radius:10px;font-size:1.1rem;cursor:pointer;flex-shrink:0")
                        sb.disable()
                        R["send_btn"]=sb

                # ── QUICK STATS ──
                with ui.element("div").classes("panel panel-hidden") as p:
                    R["panels"]["stats"]=p
                    with ui.element("div").classes("sec-header"):
                        ui.html('<span class="sec-title">Dataset Overview</span>')
                        R["stats_pill"]=ui.html('<span class="data-pill">—</span>')
                    with ui.element("div").classes("panel-scroll"):
                        with ui.element("div").classes("stats-grid") as sg:
                            R["stats_grid"]=sg
                            ui.html('<div class="no-data" style="grid-column:1/-1">Load a dataset to see statistics</div>')

                # ── QUICK QUERIES ──
                with ui.element("div").classes("panel panel-hidden") as p:
                    R["panels"]["queries"]=p
                    with ui.element("div").classes("sec-header"):
                        ui.html('<span class="sec-title">Pre-built SCM Insights</span>')
                        ui.button("↺ Refresh",on_click=lambda: refresh_all(g_df) if g_df is not None else None
                        ).style(f"padding:6px 16px;background:{ACC};color:#000;border:none;border-radius:8px;font-weight:700;font-size:.8rem")
                    with ui.element("div").classes("panel-scroll"):
                        with ui.element("div").classes("qq-grid") as qq:
                            R["qq_grid"]=qq
                            ui.html('<div class="no-data">Load a dataset to see query results</div>')

                # ── DATA EXPLORER ──
                with ui.element("div").classes("panel panel-hidden") as p:
                    R["panels"]["explorer"]=p
                    with ui.element("div").classes("ctrl-bar"):
                        xs=ui.select(options=[],label="X Axis").style(f"min-width:150px;background:{SRF2};color:{TXT}")
                        ys=ui.select(options=[],label="Y Axis").style(f"min-width:150px;background:{SRF2};color:{TXT}")
                        ct=ui.select(options=["bar","line","scatter"],value="bar",label="Chart Type").style(f"min-width:120px;background:{SRF2};color:{TXT}")
                        ui.button("Plot →",on_click=do_plot).classes("btn-accent")
                        R["x_sel"]=xs;R["y_sel"]=ys;R["ct_sel"]=ct
                    with ui.element("div").classes("panel-scroll") as ea:
                        R["exp_area"]=ea
                        with ui.element("div").classes("empty-state"):
                            ui.html('<div class="empty-icon">◑</div>')
                            ui.label("Select X and Y columns, then click Plot →")

                # ── FORECASTING ──
                with ui.element("div").classes("panel panel-hidden") as p:
                    R["panels"]["forecast"]=p
                    with ui.element("div").classes("ctrl-bar"):
                        fs=ui.select(options=[],label="Metric to Forecast").style(f"min-width:220px;background:{SRF2};color:{TXT}")
                        ui.button("Run Forecast →",on_click=do_forecast).classes("btn-accent")
                        R["fc_sel"]=fs
                    with ui.element("div").classes("panel-scroll") as fa:
                        R["fc_area"]=fa
                        with ui.element("div").classes("empty-state"):
                            ui.html('<div class="empty-icon">◫</div>')
                            ui.label("Select a numeric metric and run forecast")

    # ── EXIT CONFIRM MODAL ──
    with ui.element("div").classes("modal-overlay panel-hidden") as modal:
        R["exit_modal"]=modal
        with ui.element("div").classes("modal-box"):
            ui.html('<div class="modal-title">Exit SCM Analyst?</div>')
            ui.html(f'<div class="modal-sub">This will stop the local server and close the app.<br>All unsaved analysis will be lost.</div>')
            with ui.element("div").classes("modal-btns"):
                ui.button("Cancel",on_click=hide_exit_modal).style(
                    f"padding:9px 22px;background:{SRF2};border:1px solid {BDR};border-radius:8px;"
                    f"color:{TXT};font-family:'Syne',sans-serif;font-weight:700;font-size:.83rem")
                ui.button("⏻  Exit App",on_click=confirm_exit).style(
                    f"padding:9px 22px;background:{DGR};border:none;border-radius:8px;"
                    f"color:#fff;font-family:'Syne',sans-serif;font-weight:700;font-size:.83rem")


if __name__ in {"__main__","__mp_main__"}:
    # ── Fix 4: auto-open browser ──
    import threading as _t
    def _open_browser():
        import time; time.sleep(1.4)
        webbrowser.open("http://localhost:8080")
    _t.Thread(target=_open_browser, daemon=True).start()

    ui.run(
        title="SCM Analyst — AI by Llama 3.1",
if __name__ in {"__main__", "__mp_main__"}:
    # ── Cloud Configuration for Lightning AI ──
    # host '0.0.0.0' allows external connections (like your boss in France)
    # port 8080 is the standard port for Lightning web app exposure
    # reload=False ensures stability in a cloud environment
    ui.run(
        host='0.0.0.0', 
        port=8080, 
        reload=False, 
        title="SCM Analyst - AI Agent",
        dark=False
    )
    )
    )
