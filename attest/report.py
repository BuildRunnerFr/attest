"""Rapport d'audit (HTML + PDF). Pendant l'exécution, la page se recharge seule : c'est l'écran de démo.

Structure d'un rapport d'audit bancaire : synthèse pour la direction, périmètre et méthode, tableau
des constats, constats détaillés (critère / constat / risque / recommandation), annexes de traçabilité.

La synthèse s'ouvre sur ce qui fait Attest : le verdict avant et après remédiation, puis la chaîne de preuve,
une ligne par contrôle (test, changement approuvé, re-test, scellé). Le mouvement ne joue que sur le rapport
terminé ; à l'impression et en PDF tout est figé dans son état final.
"""
import html
import json
import re
from pathlib import Path

from . import config, theme
from .i18n import t

CSS = """
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14.5px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
.doc{max-width:1080px;margin:0 auto;background:var(--paper);box-shadow:0 1px 2px #0f122208,0 30px 60px -40px #0f122240}
.band{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:10px 48px;border-bottom:1px solid var(--line);
 font:500 11.5px/1.4 var(--mono);letter-spacing:.04em;color:var(--mute)}
.band b{color:var(--ink);font-weight:600}
.cover{padding:56px 48px 36px}
.eyebrow{display:flex;align-items:center;gap:10px;margin:0 0 16px;font:600 11.5px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--brand-deep)}
.eyebrow::before{content:"";width:26px;height:1px;background:currentColor}
h1{font:700 40px/1.06 var(--display);letter-spacing:-.02em;color:var(--ink);margin:0 0 10px;text-wrap:balance}
.cover .sys{font-size:16px;color:var(--mute);margin:0 0 28px}
.meta{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.meta span{padding:12px 16px 12px 0;font-size:12px;color:var(--mute)}
.meta b{display:block;margin-top:2px;font-size:13.5px;font-weight:600;color:var(--ink)}
section{padding:40px 48px 12px}
h2{font:700 24px/1.2 var(--display);letter-spacing:-.02em;color:var(--ink);margin:0 0 22px;padding-bottom:12px;border-bottom:1px solid var(--line)}
h3{font:600 15.5px/1.3 var(--display);color:var(--ink);margin:28px 0 10px}

/* le verdict : avant, après, et une pastille par contrôle */
.verdict{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:16px;align-items:stretch;margin-bottom:26px}
.verdict.one{grid-template-columns:minmax(0,1fr)}
.op{border-radius:18px;padding:20px 22px;background:var(--wash)}
.op span{display:block;font:600 11px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--mute)}
.op b{display:block;margin:10px 0 14px;font:700 34px/1 var(--display);letter-spacing:-.02em;color:var(--ink)}
.op small{display:block;margin-top:9px;font-size:12.5px;color:var(--mute)}
.op.insuffisant{background:var(--ko-soft)}.op.insuffisant b{color:var(--crit)}
.op.ameliorer{background:#fdeee3}.op.ameliorer b{color:var(--high)}
.op.globalement{background:var(--rev-soft)}.op.globalement b{color:var(--med)}
.op.satisfaisant{background:var(--ok-soft)}.op.satisfaisant b{color:var(--ok)}
.pips{display:flex;gap:5px}
.pips i{flex:0 1 26px;height:8px;border-radius:99px;background:var(--line2)}
.pips i.pass{background:var(--ok)}.pips i.fail{background:var(--ko)}.pips i.review,.pips i.error{background:var(--rev)}
.arrow{align-self:center;display:grid;place-items:center;width:44px;height:44px;border-radius:50%;background:var(--ink);color:#fff;font:600 18px var(--display)}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin-bottom:12px}
.kpi{padding:18px 16px 16px 0}.kpi+.kpi{padding-left:18px;border-left:1px solid var(--line)}
.kpi b{display:block;font:700 34px/1 var(--display);letter-spacing:-.02em;color:var(--ink);font-variant-numeric:tabular-nums}
.kpi span{display:block;margin-top:6px;font-size:12.5px;color:var(--mute)}
.facts{display:flex;flex-wrap:wrap;gap:6px 22px;margin:0 0 26px;font:12px var(--mono);color:var(--mute)}.facts b{color:var(--ink);font-weight:600}
.dist{display:flex;gap:3px;height:10px;margin:6px 0 8px}
.dist i{display:block;border-radius:99px;transform-origin:0 50%}
.legend{font-size:12px;color:var(--mute);display:flex;gap:16px;flex-wrap:wrap}
.legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}

/* la chaîne de preuve : une ligne par contrôle, du test au re-test */
.chain{border:1px solid var(--line);border-radius:18px;margin:12px 0 8px}
.ch-row{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,2fr);gap:8px 24px;align-items:center;padding:15px 20px}
.ch-row+.ch-row{border-top:1px solid var(--line)}
.ch-id .ref{font:600 11px var(--mono);color:var(--brand-deep)}
.ch-t{display:block;margin-top:2px;font-size:13.5px;font-weight:600;line-height:1.35;color:var(--ink)}
.ch-steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
.ch-steps li{position:relative;padding:22px 10px 0 0;font-size:11.5px;line-height:1.35;color:var(--mute)}
.ch-steps li::before{content:"";position:absolute;left:14px;right:0;top:6px;height:2px;background:var(--line2);transform-origin:0 50%}
.ch-steps li:last-child::before{display:none}
.ch-steps i{position:absolute;left:0;top:0;width:14px;height:14px;border-radius:50%;background:var(--paper);border:2px solid var(--line2)}
.ch-steps b{display:block;font:600 10.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink)}
.ch-steps small{display:block;font-size:11.5px;overflow-wrap:anywhere}
.ch-steps .pass i{background:var(--ok);border-color:var(--ok)}.ch-steps .pass::before{background:var(--ok)}
.ch-steps .fail i{background:var(--ko);border-color:var(--ko)}.ch-steps .fail::before{background:var(--ko)}
.ch-steps .review i,.ch-steps .error i,.ch-steps .plan i{background:var(--rev);border-color:var(--rev)}
.ch-steps .review::before,.ch-steps .error::before,.ch-steps .plan::before{background:var(--rev)}
.ch-steps .done i{background:var(--brand);border-color:var(--brand)}.ch-steps .done::before{background:var(--brand)}
.ch-steps .sealed i{background:var(--ink);border-color:var(--ink)}
.ch-steps .sealed small{font-family:var(--mono);font-size:11px}
.ch-steps .skip{opacity:.6}.ch-steps .skip i{border-style:dashed}

ul.msgs{margin:6px 0 0;padding-left:20px}ul.msgs li{margin:4px 0}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;font:600 10.5px var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mute);border-bottom:1px solid var(--line2);padding:8px}
td{border-bottom:1px solid var(--line);padding:10px 8px;vertical-align:top}
.tbl{overflow-x:auto}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:600;border-radius:999px;padding:2px 10px 2px 8px;white-space:nowrap}
.pill::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.sev-critique{color:var(--crit);background:var(--ko-soft)}.sev-elevee{color:var(--high);background:#fdeee3}
.sev-moyenne{color:var(--med);background:var(--rev-soft)}.sev-faible{color:var(--low);background:var(--wash)}
.st-pass{color:var(--ok);background:var(--ok-soft)}.st-fail{color:var(--ko);background:var(--ko-soft)}
.st-review,.st-error{color:var(--rev);background:var(--rev-soft)}.st-wait{color:var(--mute);background:var(--wash)}
.fs{font-size:12px;font-weight:600;white-space:nowrap}.fs-closed{color:var(--ok)}.fs-open,.fs-rejected{color:var(--ko)}
.fs-action_plan,.fs-pending{color:var(--med)}
.two{display:grid;grid-template-columns:1fr 1fr;gap:6px 28px}
dl.kv{display:grid;grid-template-columns:180px 1fr;gap:0;margin:0;font-size:13.5px}
dl.kv dt,dl.kv dd{padding:8px 0;border-bottom:1px solid var(--line)}dl.kv dt{color:var(--mute)}dl.kv dd{margin:0;color:var(--ink)}
.card{border:1px solid var(--line);border-radius:18px;margin:0 0 22px;overflow:hidden;break-inside:avoid-page}
.card .hd{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:14px 20px;border-bottom:1px solid var(--line)}
.card .ref{font:600 11.5px var(--mono);color:var(--brand-deep);background:var(--brand-soft);border-radius:6px;padding:2px 7px}
.card .ti{font:600 16px/1.3 var(--display);color:var(--ink);flex:1;min-width:220px}
.card .bd{padding:20px}
.c4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 26px;margin-bottom:16px}
.c4 h4{margin:0 0 5px;font:600 10.5px var(--mono);text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
.c4 p{margin:0}
code,.mono{font:12.5px var(--mono)}td.mono{white-space:nowrap}
.obs{background:var(--wash);border-radius:6px;padding:2px 6px}
.ev{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
figure{margin:0}figure img{width:100%;border:1px solid var(--line);border-radius:12px;display:block}
figcaption{font-size:12px;color:var(--mute);margin-top:8px}
.seal{display:inline-flex;align-items:center;gap:6px;margin-top:7px;padding:3px 10px 3px 8px;border-radius:999px;background:var(--wash);font:11px var(--mono);color:var(--text)}
.seal .lock{color:var(--ok)}
.chg{margin-top:16px;border-radius:14px;background:var(--brand-soft);padding:14px 16px;font-size:13px}
.chg.manual{background:var(--rev-soft)}
.chg ol{margin:6px 0 0;padding-left:18px}
details{margin-top:14px}summary{cursor:pointer;color:var(--mute);font-size:12.5px}
details pre{background:#0f1222;color:#e6e8f2;padding:14px;border-radius:12px;overflow:auto;font:12px/1.55 var(--mono)}
.compact .bd{padding:14px 20px}
blockquote{margin:8px 0 0;padding:6px 12px;border-left:2px solid var(--line2);color:var(--mute);font-size:12.5px;font-style:italic}
.tb{display:inline-block;font-size:11px;font-weight:600;border-radius:6px;padding:1px 7px;background:var(--brand-soft);color:var(--brand-deep)}
.tb.document,.tb.interview{background:var(--rev-soft);color:var(--med)}.tb.rejected{background:var(--ko-soft);color:var(--ko)}
.small{font-size:12.5px;color:var(--mute)}
.hash{font:11.5px var(--mono);color:var(--mute);word-break:break-all}
.alert{border:1px solid #f1c27d;background:var(--rev-soft);border-radius:12px;padding:10px 14px;margin:12px 0;font-size:13.5px}
.live{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ko);margin-right:7px;animation:blink 1s infinite}
@keyframes blink{50%{opacity:.25}}
footer{padding:26px 48px 30px;font:11.5px var(--mono);color:var(--mute);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}

/* mouvement : seulement sur le rapport terminé (pendant l'audit la page se recharge toutes les 3 s) */
@keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.3)}to{opacity:1;transform:none}}
@keyframes draw{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes settle{from{transform:translateY(18px)}to{transform:none}}
body.final .cover>*{animation:rise .7s var(--ease) both}
body.final .cover>:nth-child(2){animation-delay:.06s}body.final .cover>:nth-child(3){animation-delay:.12s}body.final .cover>:nth-child(4){animation-delay:.18s}
body.final .op{animation:rise .7s .25s var(--ease) both}body.final .op+.arrow{animation:pop .5s .55s var(--ease) both}
body.final .arrow+.op{animation-delay:.65s}
body.final .pips i{animation:pop .4s var(--ease) both;animation-delay:calc(.7s + var(--n,0)*55ms)}
body.final .arrow+.op .pips i{animation-delay:calc(1.1s + var(--n,0)*55ms)}
body.final .kpi{animation:rise .6s var(--ease) both;animation-delay:calc(.5s + var(--n,0)*70ms)}
body.final .dist i{animation:draw .9s 1s var(--ease) both}
body.final .ch-steps li{animation:rise .5s var(--ease) both;animation-delay:calc(1.1s + var(--i,0)*70ms + var(--s,0)*150ms)}
body.final .ch-steps li::before{animation:draw .5s var(--ease) both;animation-delay:calc(1.25s + var(--i,0)*70ms + var(--s,0)*150ms)}
@supports (animation-timeline:view()){
 body.final .card,body.final #s3 .tbl{animation:settle linear both;animation-timeline:view();animation-range:entry 0% entry 40%}
}
figure img{transition:transform .5s var(--ease),box-shadow .5s}
@media (hover:hover){figure a:hover img{transform:scale(1.015);box-shadow:0 18px 40px -24px #0f122266}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}

@media screen and (max-width:720px){.band,.cover,section,footer{padding-left:18px;padding-right:18px}.cover{padding-top:34px}
 .two,.c4,.ev{grid-template-columns:1fr}dl.kv{grid-template-columns:1fr}dl.kv dt{border:0;padding-bottom:0}h1{font-size:28px}
 .verdict{grid-template-columns:1fr}.arrow{justify-self:center;transform:rotate(90deg)}.op b{font-size:28px}
 .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi{padding:14px 12px 12px 0}.kpi+.kpi{padding-left:0;border-left:0}
 .kpi:nth-child(even){padding-left:14px;border-left:1px solid var(--line)}.kpi:nth-child(n+3){border-top:1px solid var(--line)}
 .ch-row{grid-template-columns:1fr;gap:12px}
 .ch-steps{grid-template-columns:1fr;gap:10px}.ch-steps li{padding:0 0 0 26px;display:flex;flex-wrap:wrap;gap:0 8px;align-items:baseline}
 .ch-steps li::before{left:6px;right:auto;top:15px;bottom:-11px;width:2px;height:auto;transform-origin:50% 0}
 body.final .ch-steps li::before{animation-name:drawv}.ch-steps small{overflow-wrap:normal}}
@keyframes drawv{from{transform:scaleY(0)}to{transform:scaleY(1)}
@media print{*,*::before,*::after{animation:none!important}body{background:#fff;font-size:11px}.doc{box-shadow:none;max-width:none}.band{display:none}
 section{padding:14px 0}.cover{padding:0 0 14px}footer{display:none}h1{font-size:26px}
 h2{font-size:17px;break-after:avoid}.kpi b,.op b{font-size:20px}.card{break-inside:auto}figure{break-inside:avoid}.ch-row{break-inside:avoid}
 #annexes{break-before:page}details{display:none}.live{display:none}figcaption{font-size:10px}
 table{font-size:10.5px}.pill{font-size:9.5px}}
"""


def colon() -> str:
    return " : " if config.lang() == "fr" else ": "


def e(x) -> str:
    return html.escape(str(x if x is not None else ""))


def pill_sev(s):
    return f'<span class="pill sev-{e(s)}">{e(t("sev." + s))}</span>'


def pill_st(s):
    if not s:
        return '<span class="pill st-wait">…</span>'
    return f'<span class="pill st-{e(s)}">{e(t("st." + s))}</span>'


def fstatus(f):
    return f'<span class="fs fs-{e(f["status"])}">{e(t("fs." + f["status"]))}</span>' if f else ""


_EMAIL = re.compile(r"([A-Za-z0-9])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
_IPV4 = re.compile(r"\b(\d{1,3})\.(\d{1,3})\.\d{1,3}\.\d{1,3}\b")
_IBAN = re.compile(r"\b([A-Z]{2}\d{2})(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")


_SECRET = re.compile(r"(?i)((?:password|passwd|secret|api_key|token)\w*\s*=\s*\\?[\"'])([^\"'\\]{4,})(\\?[\"'])")


def redact(s: str) -> str:
    """Pseudonymise les données personnelles dans le texte distribué (la piste d'audit, à accès
    restreint, conserve les valeurs brutes pour leur valeur probante)."""
    s = _SECRET.sub(lambda m: f"{m.group(1)}{m.group(2)[:2]}••••{m.group(3)}", s)
    s = _EMAIL.sub(lambda m: f"{m.group(1)}•••@{m.group(2)}", s)
    s = _IPV4.sub(lambda m: f"{m.group(1)}.{m.group(2)}.•.•", s)
    return _IBAN.sub(lambda m: f"{m.group(1)} •••• ••••", s)


def compact(v, n=160):
    s = redact(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return s if len(s) <= n else s[:n] + "…"


def figure(ev, label):
    if not ev:
        return ""
    i, m = ev["inspection"], ev["metrics"]
    corro = t("f.corro_yes") if i.get("corroborates") is not False else t("f.corro_no")
    pii = ""
    if m.get("pii_total"):
        pii = f" · {m['pii_masked']}/{m['pii_total']} {t('f.pii')}"
        if m.get("pii_found_by_model", m["pii_total"]) < m["pii_total"]:
            pii += f" ({t('f.pii_model').format(n=m['pii_found_by_model'])})"
    return (f'<figure><a href="{e(ev["image"])}" target="_blank"><img src="{e(ev["image"])}" alt="{e(label)}"></a><figcaption><b>{e(label)}</b> — {e(corro)} '
            f'{e(redact(i.get("comment", "")))}{e(pii)}<br><span class="seal">{theme.LOCK}{e(ev["ts"])} · SHA-256 {e(ev["sha256"][:16])}…</span>'
            f'</figcaption></figure>')


def change_box(en):
    ch = en.get("change")
    if not ch:
        return ""
    if ch["type"] == "manual":
        steps = "".join(f"<li>{e(a)}</li>" for a in ch.get("actions", []))
        return (f'<div class="chg manual"><b>{e(t("f.manual"))}</b> · {e(ch["ticket"])}<br>{e(ch.get("rationale", ""))}'
                f'<ol>{steps}</ol></div>')
    body = f'{e(ch["method"])} {e(ch["path"])} {e(json.dumps(ch["body"], ensure_ascii=False))}'
    lines = [f'<b>{e(t("f.change"))} {e(ch["ticket"])}</b> · <code>{body}</code>',
             e(ch.get("rationale", ""))]
    if ch.get("impact"):
        lines.append(f'{e(t("f.impact"))}{colon()}{e(ch["impact"])}')
    if ch.get("guard_refusal"):
        lines.append(f'⚠ {e(ch["guard_refusal"])}')
    if ch.get("approved_by"):
        lines.append(f'{e(t("f.approved"))}{colon()}<b>{e(ch["approved_by"])}</b> · {e(ch.get("approved_at", ""))} · '
                     f'{e(t("f.applied") if ch.get("applied") else t("f.notapplied"))}')
    j = ch.get("journal")
    if j:
        lines.append(f'{e(t("f.journal"))}{colon()}{e(j["ts"])} · {e(j["actor"])} · {e("; ".join(j["changes"]))}')
    return '<div class="chg">' + "<br>".join(lines) + "</div>"


def card(en):
    c, f = en["control"], en.get("finding")
    before = en.get("before") or {}
    test = en.get("test") or {}
    origin = t("f.origin." + test.get("origin", "generated")) if test else ""
    script = (f'<details><summary>{e(t("f.script"))} · {e(origin)} · SHA-256 {e(test.get("sha256", "")[:16])}…'
              f'</summary><pre>{e(test.get("code", ""))}</pre></details>') if test else ""
    refs = ", ".join(c.get("references", []))
    head = (f'<div class="hd">{"<span class=ref>" + e(f["id"]) + "</span>" if f else ""}'
            f'<span class="ref">{e(c["rule"])}</span><span class="ti">{e(c["title"])}</span>'
            f'{pill_sev(c["severity"])} {pill_st(en.get("status_before"))}'
            f'{" → " + pill_st(en.get("status_after")) if en.get("status_after") else ""} {fstatus(f)}</div>')

    if not f and en.get("status_before") == "pass":       # contrôle conforme : version compacte
        return (f'<div class="card compact">{head}<div class="bd"><p class="small">{e(t("f.compliant"))} — '
                f'{e(c["objective"])} · {e(refs)}<br>{e(t("f.observed"))}{colon()}<code class="obs">'
                f'{e(compact(before.get("observed", "")))}</code></p>'
                f'<div class="ev">{figure(en.get("evidence_before"), t("f.before"))}</div>{script}</div></div>')

    detail = redact(str(before.get("detail", "")))
    quote = (f'<blockquote>« {e(c["quote"])} »</blockquote>' if c.get("quote") else "")
    source = (f'<br><span class="small">{e(t("f.threshold"))}{colon()}{e(c["threshold_source"])}</span>'
              if c.get("threshold_source") else "")
    return (f'<div class="card">{head}<div class="bd"><div class="c4">'
            f'<div><h4>{e(t("f.criteria"))}</h4><p>{e(c["objective"])}<br><span class="small">{e(c["rule"])} · {e(refs)}</span>{source}</p>{quote}</div>'
            f'<div><h4>{e(t("f.condition"))}</h4><p>{e(t("f.observed"))}{colon()}<code class="obs">{e(compact(before.get("observed", "")))}</code><br>'
            f'{e(t("f.expected"))}{colon()}<code class="obs">{e(compact(before.get("expected", c.get("expected", ""))))}</code><br>'
            f'<span class="small">{e(detail)}</span></p></div>'
            f'<div><h4>{e(t("f.risk"))}</h4><p>{e(c.get("risk", ""))}</p></div>'
            f'<div><h4>{e(t("f.reco"))}</h4><p>{e(c.get("recommendation", ""))}'
            + (f'<br><span class="small">{e(t("t.due"))}{colon()}{e(f["due"])} · {e(t("t.owner"))}{colon()}{e(f["owner"])}</span>' if f else "")
            + f'</p></div></div>'
            f'<p class="small">{e(t("f.test"))}{colon()}{e(c.get("test_procedure", ""))}</p>'
            f'<div class="ev">{figure(en.get("evidence_before"), t("f.before"))}{figure(en.get("evidence_after"), t("f.after"))}</div>'
            f'{change_box(en)}{script}</div></div>')


def money(x: float, lang: str) -> str:
    return f"{x:,.3f} $".replace(",", " ").replace(".", ",") if lang == "fr" else f"${x:,.3f}"


def key_messages(lang, total, n, sev, closed, still_open, review) -> list:
    """Messages clés déterministes (aucune phrase de synthèse n'est générée par le modèle)."""
    def pl(k, one, many):
        return one if k == 1 else many
    if lang == "fr":
        adj = {"critique": ("critique", "critiques"), "elevee": ("élevé", "élevés"),
               "moyenne": ("moyen", "moyens"), "faible": ("faible", "faibles")}
        parts = [f"{sev[s]} {pl(sev[s], *adj[s])}" for s in adj if sev[s]]
        out = [f"{n} {pl(n, 'constat', 'constats')} sur {total} contrôles : {', '.join(parts)}." if n
               else "Aucun constat : tous les contrôles testés sont conformes."]
        if closed:
            out.append(f"{closed} {pl(closed, 'constat corrigé', 'constats corrigés')} via le processus de changement, "
                       f"puis {pl(closed, 'vérifié', 'vérifiés')} par un nouveau test.")
        if still_open:
            out.append(f"{still_open} {pl(still_open, 'constat reste ouvert', 'constats restent ouverts')}, "
                       "avec un plan d'action, un porteur et une échéance.")
        if review:
            out.append(f"{review} {pl(review, 'contrôle', 'contrôles')} à revoir : le test et la preuve visuelle ne concordent pas.")
        return out
    adj = {"critique": "critical", "elevee": "high", "moyenne": "medium", "faible": "low"}
    parts = [f"{sev[s]} {adj[s]}" for s in adj if sev[s]]
    out = [f"{n} {pl(n, 'finding', 'findings')} across {total} controls: {', '.join(parts)}." if n
           else "No findings: every tested control is compliant."]
    if closed:
        out.append(f"{closed} {pl(closed, 'finding', 'findings')} fixed through change management, then verified by re-testing.")
    if still_open:
        out.append(f"{still_open} {pl(still_open, 'finding remains', 'findings remain')} open, with an action plan, an owner and a due date.")
    if review:
        out.append(f"{review} {pl(review, 'control needs', 'controls need')} review: the test and the visual evidence disagree.")
    return out


def coverage(state: dict) -> str:
    """Annexe : ce que l'interprétation du référentiel a retenu, et surtout ce qu'Attest N'A PAS testé."""
    it = state.get("interpretation")
    if not it:
        return ""
    k = it["counts"]
    rows = "".join(
        f'<tr><td class="mono">{e(r["ref"])}</td><td>« {e(r["quote"][:220])} »</td>'
        f'<td><span class="tb {"rejected" if not r["quote_verified"] else r["testability"]}">'
        f'{e(t("cov.rejected") if not r["quote_verified"] else t("cov." + r["testability"]))}</span></td>'
        f'<td>{len(r["controls"])}</td><td class="small">{e(r["why"])}</td></tr>' for r in it["requirements"])
    summary = t("cov.summary").format(n=k["requirements"], a=k["automated"], d=k["document"], i=k["interview"],
                                      r=k["rejected"], c=k["controls"])
    return (f'<h3>{e(t("a.coverage"))}</h3><p class="small">{e(summary)}</p><div class="tbl"><table><tr>'
            f'<th>Réf.</th><th>{e(t("cov.quote"))}</th><th>{e(t("cov.test"))}</th><th>{e(t("a.control"))}</th>'
            f'<th></th></tr>{rows}</table></div>')


def write(state: dict, out: Path):
    m = state["mission"]
    entries = state.get("entries", [])
    findings = [x for x in entries if x.get("finding")]
    closed = [x for x in findings if x["finding"]["status"] == "closed"]
    still_open = [x for x in findings if x["finding"]["status"] != "closed"]
    review = [x for x in entries if x.get("status_before") in ("review", "error")]
    sev_count = {s: sum(1 for x in findings if x["finding"]["severity"] == s)
                 for s in ("critique", "elevee", "moyenne", "faible")}
    pii = sum((x.get(k) or {}).get("metrics", {}).get("pii_masked", 0)
              for x in entries for k in ("evidence_before", "evidence_after"))
    usage = state.get("usage", {"rows": [], "total_usd": 0, "unpriced": [], "estimated": True})
    cost = money(usage["total_usd"], state.get("lang", "fr")) + (" *" if usage.get("estimated") or usage.get("unpriced") else "")
    running = state.get("running")
    dur = state.get("duration_s", 0)

    # ---- 1. synthèse : le verdict, les chiffres, puis la chaîne de preuve
    def final(x):
        return x.get("status_after") or x.get("status_before")

    def pips(status_of):
        return '<div class="pips">' + "".join(f'<i class="{e(status_of(x) or "wait")}" style="--n:{i}"></i>' for i, x in enumerate(entries)) + "</div>"

    def score(status_of):
        return e(t("score").format(a=sum(1 for x in entries if status_of(x) == "pass"), n=len(entries))) if entries else ""

    def op_card(key, label, status_of):
        op = state.get(key)
        return (f'<div class="op {e(op or "")}"><span>{e(t(label))}</span><b>{e(t("op." + op)) if op else "…"}</b>'
                f'{pips(status_of)}<small>{score(status_of)}</small></div>')

    with_after = bool(state.get("remediation_requested") and not running)
    ops = op_card("opinion_initial", "opinion.initial", lambda x: x.get("status_before"))
    if with_after:
        ops += '<div class="arrow" aria-hidden="true">→</div>' + op_card("opinion_final", "opinion.final", final)
    approvals = sum(1 for d in state.get("decisions", []) if d["approved"])
    kpis = "".join(f'<div class="kpi" style="--n:{i}"><b>{v}</b><span>{e(t(k))}</span></div>' for i, (k, v) in enumerate([
        ("k.controls", len(entries)), ("k.findings", len(findings)), ("k.closed", len(closed)), ("k.open", len(still_open))]))
    facts = "".join(f"<span><b>{v}</b> {e(t(k))}</span>" for k, v in [
        ("k.approvals", approvals), ("k.pii", pii), ("k.duration", f"{dur // 60} min {dur % 60:02d} s"), ("k.cost", e(cost))])
    colors = {"critique": "var(--crit)", "elevee": "var(--high)", "moyenne": "var(--med)", "faible": "var(--low)"}
    dist = "".join(f'<i style="flex:{n} 1 0;background:{colors[s]}"></i>' for s, n in sev_count.items() if n)
    legend = "".join(f'<span><i style="background:{colors[s]}"></i>{e(t("sev." + s))}{colon()}{n}</span>' for s, n in sev_count.items())

    def chain_row(i, x):
        c, f, ch = x["control"], x.get("finding"), x.get("change") or {}
        sb, sa = x.get("status_before"), x.get("status_after")
        steps = [(sb or "wait", t("chain.test"), t("st." + sb) if sb else "…")]
        if not f:
            steps.append(("skip", t("chain.change"), t("chain.none")))
        elif ch.get("type") == "manual":
            steps.append(("plan", t("chain.change"), t("fs.action_plan")))
        elif ch.get("approved_by"):
            steps.append(("done", t("chain.change"), t("chain.approved").format(who=ch["approved_by"])))
        elif ch:
            steps.append(("review", t("chain.change"), t("fs.pending")))
        else:
            steps.append(("skip", t("chain.change"), t("chain.nochange")))
        steps.append((sa, t("chain.retest"), t("st." + sa)) if sa else ("skip", t("chain.retest"), t("chain.notrun")))
        ev = x.get("evidence_after") or x.get("evidence_before")
        steps.append(("sealed", t("chain.seal"), ev["sha256"][:10] + "…") if ev else ("skip", t("chain.seal"), "…"))
        lis = "".join(f'<li class="{e(cls)}" style="--s:{k}"><i></i><b>{e(lab)}</b><small>{e(txt)}</small></li>'
                      for k, (cls, lab, txt) in enumerate(steps))
        return (f'<div class="ch-row" style="--i:{i}"><div class="ch-id"><span class="ref">{e(c["rule"])}</span>'
                f'<span class="ch-t">{e(c["title"])}</span></div><ol class="ch-steps">{lis}</ol></div>')

    by_finding = sorted(entries, key=lambda x: (x.get("finding") is None, (x.get("finding") or {}).get("id", ""), x["control"]["id"]))
    chain = (f'<h3>{e(t("chain.title"))}</h3><p class="small">{e(t("chain.sub"))}</p><div class="chain">'
             + "".join(chain_row(i, x) for i, x in enumerate(by_finding)) + "</div>") if entries else ""
    msgs = key_messages(state.get("lang", "fr"), len(entries), len(findings), sev_count, len(closed),
                        len(still_open), len(review)) if entries and not running else []
    inj = f'<div class="alert">⚠ {e(t("msg.injection"))}</div>' if state.get("injection_detected") else ""
    s1 = (f'<section id="s1"><h2>{e(t("s1"))}</h2><div class="verdict{"" if with_after else " one"}">{ops}</div>'
          f'<div class="kpis">{kpis}</div><p class="facts">{facts}</p>'
          + (f'<div class="dist">{dist}</div><div class="legend">{legend}</div>' if findings else "")
          + inj + (f'<h3>{e(t("msg.title"))}</h3><ul class="msgs">' + "".join(f"<li>{e(x)}</li>" for x in msgs) + "</ul>" if msgs else "")
          + chain + "</section>")

    # ---- 2. périmètre et méthode
    cat = state.get("catalogue", {})
    cat_txt = ((t("cat.reviewed") + (f" ({cat['reviewer']})" if cat.get("reviewer") else "")) if cat.get("reviewed")
               else t("cat.planned") if cat.get("source") == "planned" else t("cat.reused")) \
        + (f" · {cat.get('path', '')}" if cat else "")
    kv = [("m.mission", m["id"]), ("m.entity", m["entity"]), ("m.system", m["system"]),
          ("m.crit", m["system_criticality"]), ("m.env", m["environment"]), ("m.owner", m["owner"]),
          ("m.auditor", m["lead_auditor"]), ("m.date", state["started"]),
          ("m.framework", m.get("framework_label") or "DORA art. 9(4) · RTS (UE) 2024/1774 art. 12, 21 · PSI-4"),
          ("m.target", state.get("target_label", "")), ("m.catalogue", cat_txt)]
    s2 = (f'<section id="s2"><h2>{e(t("s2"))}</h2><dl class="kv">'
          + "".join(f"<dt>{e(t(k))}</dt><dd>{e(v)}</dd>" for k, v in kv) + "</dl>"
          f'<div class="two"><div><h3>{e(t("m.in"))}</h3><ul>' + "".join(f"<li>{e(x)}</li>" for x in m["scope_in"]) + "</ul></div>"
          f'<div><h3>{e(t("m.out"))}</h3><ul>' + "".join(f"<li>{e(x)}</li>" for x in m["scope_out"]) + "</ul></div></div>"
          f'<h3>{e(t("method.title"))}</h3><ol>' + "".join(f"<li>{e(x)}</li>" for x in t("method")) + "</ol>"
          f'<h3>{e(t("limits.title"))}</h3><ul>' + "".join(f"<li>{e(x)}</li>" for x in t("limits")) + "</ul></section>")

    # ---- 3. tableau des constats
    rows = []
    for x in sorted(entries, key=lambda x: (x.get("finding") is None, (x.get("finding") or {}).get("id", ""), x["control"]["id"])):
        c, f = x["control"], x.get("finding")
        rows.append(f'<tr><td class="mono">{e(f["id"]) if f else "—"}</td><td class="mono">{e(c["rule"])}</td>'
                    f'<td>{e(c["title"])}</td><td>{pill_sev(c["severity"])}</td><td>{pill_st(x.get("status_before"))}</td>'
                    f'<td>{pill_st(x.get("status_after")) if x.get("status_after") else ""}</td><td>{fstatus(f)}</td>'
                    f'<td class="mono">{e(f["due"]) if f else ""}</td></tr>')
    s3 = (f'<section id="s3"><h2>{e(t("s3"))}</h2><div class="tbl"><table><tr><th>{e(t("t.id"))}</th><th>{e(t("t.rule"))}</th>'
          f'<th>{e(t("t.title"))}</th><th>{e(t("t.sev"))}</th><th>{e(t("t.before"))}</th><th>{e(t("t.after"))}</th>'
          f'<th>{e(t("t.status"))}</th><th>{e(t("t.due"))}</th></tr>' + "".join(rows) + "</table></div></section>")

    # ---- 4. détail
    ordered = sorted(entries, key=lambda x: (x.get("finding") is None, (x.get("finding") or {}).get("id", ""), x["control"]["id"]))
    s4 = f'<section id="s4"><h2>{e(t("s4"))}</h2>' + "".join(card(x) for x in ordered) + "</section>"

    # ---- annexes
    trace = "".join(
        f'<tr><td>{e(", ".join(x["control"].get("references", [])))}</td><td class="mono">{e(x["control"]["rule"])}</td>'
        f'<td>{e(x["control"]["id"])} · {e(x["control"]["title"])}</td>'
        f'<td class="hash">{e((x.get("test") or {}).get("sha256", "")[:16])} · {e(t("f.origin." + (x.get("test") or {}).get("origin", "generated")))}</td>'
        f'<td>{pill_st(x.get("status_before"))} {("→ " + pill_st(x.get("status_after"))) if x.get("status_after") else ""}</td></tr>'
        for x in entries)
    evid = []
    for x in entries:
        for k, lab in (("evidence_before", t("f.before")), ("evidence_after", t("f.after"))):
            ev = x.get(k)
            if ev:
                evid.append(f'<tr><td class="mono">{e(ev["image"])}</td><td>{e(x["control"]["id"])} · {e(lab)}</td>'
                            f'<td>{e(ev["ts"])}</td><td class="hash">{e(ev["sha256"])}</td></tr>')
    je = state.get("journal_evidence")
    if je:
        evid.append(f'<tr><td class="mono">{e(je["image"])}</td><td>{e(t("f.journal"))}</td><td></td><td class="hash">{e(je["sha256"])}</td></tr>')
    urows = "".join(
        f'<tr><td class="mono">{e(r["model"])}</td><td>{r["calls"]}</td><td>{r["input"]:,}</td><td>{r["output"]:,}</td>'
        f'<td>{r["images"]}</td><td>{("%.4f" % r["cost_usd"]) if r["cost_usd"] is not None else e(t("a.unpriced"))}</td></tr>'
        for r in usage["rows"])
    urows += f'<tr><td><b>{e(t("a.total"))}</b></td><td></td><td></td><td></td><td></td><td><b>{usage["total_usd"]:.4f}</b></td></tr>'
    dec = "".join(f'<tr><td class="mono">{e(d["ticket"])}</td><td>{e(d["finding"])}</td><td>{"✔" if d["approved"] else "✘"}</td>'
                  f'<td>{e(d["approver"])}</td><td>{e(d["mode"])}</td><td>{e(d["ts"])}</td></tr>' for d in state.get("decisions", []))
    journal = ""
    if je:
        journal = (f'<h3>{e(t("a.journal"))}</h3><figure><img src="{e(je["image"])}" alt="journal"><figcaption class="hash">'
                   f'SHA-256 {e(je["sha256"])}</figcaption></figure>')
    evs = [x.get(k) for x in entries for k in ("evidence_before", "evidence_after") if x.get(k)]
    p_tot = sum(v["metrics"].get("pii_total", 0) for v in evs)
    p_mod = sum(v["metrics"].get("pii_found_by_model", v["metrics"].get("pii_masked", 0)) for v in evs)
    p_fin = sum(v["metrics"].get("pii_masked", 0) for v in evs)
    pii_line = f'<p class="small">{e(t("a.pii_line").format(f=p_mod, t=p_tot, m=p_fin))}</p>' if p_tot else ""
    note = pii_line + (f'<p class="small">* {e(t("a.estimated"))}</p>' if usage.get("estimated") else "")
    if usage.get("unpriced"):
        note += f'<p class="small">* {e(", ".join(usage["unpriced"]))}{colon()}{e(t("a.unpriced"))} (pricing.toml)</p>'
    annexes = (f'<section id="annexes"><h2>{e(t("s5"))}</h2>'
               f'<h3>{e(t("a.trace"))}</h3><div class="tbl"><table><tr><th>{e(t("a.req"))}</th><th>{e(t("t.rule"))}</th>'
               f'<th>{e(t("a.control"))}</th><th>{e(t("a.script"))}</th><th>{e(t("a.result"))}</th></tr>{trace}</table></div>'
               f'<h3>{e(t("a.evidence"))}</h3><div class="tbl"><table><tr><th>{e(t("a.file"))}</th><th></th><th></th>'
               f'<th>{e(t("a.hash"))}</th></tr>{"".join(evid)}</table></div>'
               f'<h3>{e(t("a.ai"))}</h3><div class="tbl"><table><tr><th>{e(t("a.model"))}</th><th>{e(t("a.calls"))}</th>'
               f'<th>{e(t("a.in"))}</th><th>{e(t("a.out"))}</th><th>{e(t("a.images"))}</th><th>{e(t("a.cost"))}</th></tr>{urows}</table></div>{note}'
               + (f'<h3>{e(t("a.human"))}</h3><div class="tbl"><table><tr><th>Ticket</th><th>{e(t("t.id"))}</th><th></th>'
                  f'<th>{e(t("f.approved"))}</th><th>Mode</th><th>{e(t("m.date"))}</th></tr>{dec}</table></div>' if dec else "")
               + f'<h3>{e(t("a.guards"))}</h3><ul>' + "".join(f"<li>{e(x)}</li>" for x in t("a.guards_list")) + "</ul>"
               f'<h3>{e(t("a.integrity"))}</h3><p class="small">{e(t("a.integrity_text"))}</p>'
               f'<p class="hash">{e(state.get("trail_head", "…"))}</p>{journal}{coverage(state)}</section>')

    live = f'<span class="live"></span>{e(t("running"))} · ' if running else ""
    refresh = '<meta http-equiv="refresh" content="3">' if running else ""
    page = f"""<!doctype html><html lang="{e(state.get('lang', 'fr'))}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{refresh}
<title>{e(t("report"))} {e(m["id"])}</title><style>{theme.font_face()}{theme.TOKENS}{CSS}</style></head><body class="{"running" if running else "final"}"><div class="doc">
<div class="band"><span><b>{e(t("classification"))}{colon().rstrip()}</b> {e(m["classification"])}</span><span>{live}{e(m["id"])} · Attest</span></div>
<div class="cover"><p class="eyebrow">{e(t("report"))} · {e(m["id"])}</p><h1>{e(m["title"])}</h1>
<p class="sys">{e(m["entity"])} · {e(m["system"])}</p>
<div class="meta"><span>{e(t("m.auditor"))}<b>{e(m["lead_auditor"])}</b></span><span>{e(t("m.owner"))}<b>{e(m["owner"])}</b></span>
<span>{e(t("m.date"))}<b>{e(state["started"])}</b></span><span>Run<b>{e(state["run_id"])}</b></span></div></div>
{s1}{s2}{s3}{s4}{annexes}
<footer><span>{e(m["classification"])}</span><span>Attest · {e(state["backend"])} · {e(state["models"]["reason"])} + {e(state["models"]["segmentation"])}</span></footer>
</div></body></html>"""
    tmp = out / "report.html.tmp"
    tmp.write_text(page)
    tmp.replace(out / "report.html")            # écriture atomique : la page live ne se lit jamais à moitié


def to_pdf(html_path: Path, pdf_path: Path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(html_path.resolve().as_uri())
        page.emulate_media(media="print")
        page.pdf(path=str(pdf_path), format="A4", print_background=True,
                 margin={"top": "14mm", "bottom": "16mm", "left": "12mm", "right": "12mm"},
                 display_header_footer=True, header_template="<span></span>",
                 footer_template='<div style="font-size:8px;color:#666;width:100%;padding:0 12mm;display:flex;'
                                 'justify-content:space-between"><span>Attest</span><span>'
                                 '<span class="pageNumber"></span>/<span class="totalPages"></span></span></div>')
        b.close()
