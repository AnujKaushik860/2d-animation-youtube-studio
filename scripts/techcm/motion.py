"""Style 5 - MOTION (YouTube Explainer & Motion Graphics): kinetic typography, animated line/bar charts,
progress gauges, icon callout cards, checklists, lower thirds, and responsive 16:9 / 9:16 comparison splits.
"""
import math

from . import core as _C
from .core import *  # noqa: F401,F403
from .core import cairo

THEMES = {
    "dark": dict(bg0="#0A0F1A", bg1="#141F35", card="#111A2B", border="#243554", text="#F8FAFC", muted="#94A3B8", grid="#2B4268"),
    "slate": dict(bg0="#0F172A", bg1="#1E293B", card="#182234", border="#334155", text="#F8FAFC", muted="#94A3B8", grid="#3B4E6B"),
    "cream": dict(bg0="#F5EFE2", bg1="#E9DEC8", card="#FCF9F2", border="#D2C3A8", text="#1E1B18", muted="#5C5349", grid="#CBBFA8"),
    "emerald": dict(bg0="#061A17", bg1="#0D2E28", card="#0A2420", border="#1F4E45", text="#F0FDF4", muted="#86EFAC", grid="#1D4A40"),
    "crimson": dict(bg0="#1A0B10", bg1="#2D121B", card="#230E15", border="#542334", text="#FFF1F2", muted="#FDA4AF", grid="#4D2130"),
}


def backdrop(ctx, t, theme="dark", grid=True, accent="#38BDF8", particles=True, cam_x=0.0):
    """Animated gradient + subtle architectural grid + soft glows + ambient dust."""
    T = THEMES[theme] if isinstance(theme, str) else theme
    W, H = _C.W, _C.H
    ctx.set_source(lin(0, 0, W, H, [(0, T["bg0"]), (1, T["bg1"])]))
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    # Soft moving ambient light blobs
    gx1 = W * 0.22 + 90 * math.sin(t * 0.4) - cam_x * 0.1
    gy1 = H * 0.28 + 50 * math.cos(t * 0.35)
    glow(ctx, gx1, gy1, max(W, H) * 0.42, accent, 0.13)
    glow(ctx, W * 0.80 - 70 * math.sin(t * 0.3), H * 0.78, max(W, H) * 0.38, T["border"], 0.16)

    if grid:
        step = 72
        ox = -(cam_x * 0.2) % step
        for x in range(int(ox) - step, W + step, step):
            ctx.move_to(x, 0)
            ctx.line_to(x, H)
            stroke(ctx, T["grid"], 1.2, 0.16)
        for y in range(0, H + step, step):
            ctx.move_to(0, y)
            ctx.line_to(W, y)
            stroke(ctx, T["grid"], 1.2, 0.16)

    if particles:
        Particles("dust", count=36, seed=19, colors=(accent, T["text"])).draw(ctx, t, a=0.45)


def kinetic_title(ctx, lines, t, t0=0.0, accent="#F5C242", sub=None, theme="dark", y=None, size=None, underline_line=None):
    """Masked slide-up kinetic typography with optional accent underline brush."""
    T = THEMES[theme] if isinstance(theme, str) else theme
    W, H = _C.W, _C.H
    d = t - t0
    if d < 0:
        return
    vert = _C.is_vertical()
    sz = size or (74 if vert else 88)
    lh = sz * 1.22
    cy = (H * 0.42 if y is None else y) - (len(lines) - 1) * lh * 0.5
    max_w = W * (0.86 if vert else 0.82)

    for i, line in enumerate(lines):
        lu = seg(d, i * 0.16, i * 0.16 + 0.45)
        e = ease_out(lu, 3)
        if lu <= 0:
            continue
        ly = cy + i * lh
        lsz = fit(ctx, line, max_w, "display", sz, bold=True)
        # Clip band so text slides cleanly out of an invisible floor mask
        ctx.save()
        ctx.rectangle(0, ly - lsz * 1.05, W, lsz * 1.35)
        ctx.clip()
        offset_y = (1 - e) * lsz * 1.15
        text(ctx, line, W / 2, ly + offset_y, lsz, T["text"], "display", bold=True, align="center", a=clamp(lu * 2.5), shadow=("#000000", 0, 6, 0.45))
        ctx.restore()

        if underline_line == i:
            uu = seg(d, i * 0.16 + 0.35, i * 0.16 + 0.80)
            if uu > 0:
                tw = text_w(ctx, line, "display", lsz, bold=True)
                x0 = W / 2 - tw / 2
                brush(ctx, [(x0 - 8, ly + 14), (W / 2, ly + 18), (x0 + tw + 8, ly + 13)], accent, 10, ease_io(uu), taper=0.15, seed=i + 3)

    if sub:
        su = seg(d, len(lines) * 0.16 + 0.15, len(lines) * 0.16 + 0.6)
        if su > 0:
            text(ctx, sub, W / 2, cy + len(lines) * lh + 16, sz * 0.38, accent, "sans", bold=True, align="center", a=su, max_w=max_w)


def stat_card(ctx, x, y, w, h, label, v0, v1, u=1.0, fmt="{:,.0f}", unit=None, accent="#F5C242", theme="dark", delta=None):
    """Animated KPI / metric card with spring entrance, rolling counter, and optional delta pill."""
    if u <= 0:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    e = back_out(seg(u, 0, 0.45), 1.6)
    k = max(0.05, 0.82 + 0.18 * e)
    al = clamp(seg(u, 0, 0.25))
    ctx.save()
    ctx.translate(x + w / 2, y + h / 2)
    ctx.scale(k, k)
    ctx.translate(-w / 2, -h / 2)
    drop_shadow(ctx, 0, 0, w, h, 18, 22, 0.35 * al, 12)
    rrect(ctx, 0, 0, w, h, 18)
    fill(ctx, T["card"], 0.96 * al, keep=True)
    stroke(ctx, T["border"], 2.5, al)
    # Accent top bar
    rrect(ctx, 24, 0, w - 48, 5, 3)
    fill(ctx, accent, al)
    text(ctx, label, 28, 48, 26, T["muted"], "cond", bold=True, track=0.06, a=al, max_w=w - 56)
    val_str = count(v0, v1, seg(u, 0.15, 1.0), fmt)
    text(ctx, val_str, 28, h * 0.65, min(h * 0.36, 86), accent, "display", bold=True, a=al, max_w=w - 56)
    if unit:
        text(ctx, unit, 28, h - 26, 24, T["text"], "mono", a=al * 0.85, max_w=w - 140)
    if delta and u > 0.45:
        du = seg(u, 0.45, 0.78)
        dw = text_w(ctx, delta, "mono", 22, bold=True) + 28
        dx, dy = w - dw - 24, h - 54
        rrect(ctx, dx, dy, dw, 36, 18)
        fill(ctx, accent, 0.26 * du * al, keep=True)
        stroke(ctx, accent, 2.2, 0.9 * du * al)
        text(ctx, delta, dx + dw / 2, dy + 25, 22, accent, "mono", bold=True, align="center", a=du * al)
    ctx.restore()


def line_chart(ctx, x, y, w, h, values, u=1.0, labels=None, title=None, accent="#00E5FF", fill_area=True, theme="dark", fmt="{:,.0f}"):
    """Self-drawing smooth spline chart with glowing area fill, grid lines, and riding end-value badge."""
    if u <= 0 or len(values) < 2:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    pad_l, pad_r, pad_t, pad_b = 76, 48, 86 if title else 44, 62
    rrect(ctx, x, y, w, h, 20)
    fill(ctx, T["card"], 0.94, keep=True)
    stroke(ctx, T["border"], 2.5)
    if title:
        text(ctx, title, x + 32, y + 50, 32, T["text"], "cond", bold=True, track=0.05, max_w=w - 64)

    px0, py0 = x + pad_l, y + pad_t
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    vmin, vmax = min(values), max(values)
    span = (vmax - vmin) or 1.0
    vmin_p, vmax_p = vmin - span * 0.12, vmax + span * 0.15

    # Horizontal reference grid
    for k in range(5):
        gy = py0 + ph * k / 4
        ctx.move_to(px0, gy)
        ctx.line_to(px0 + pw, gy)
        stroke(ctx, T["grid"], 1.2, 0.4)

    raw_pts = []
    n = len(values)
    for i, v in enumerate(values):
        vx = px0 + pw * i / (n - 1)
        vy = py0 + ph * (1 - (v - vmin_p) / (vmax_p - vmin_p))
        raw_pts.append((vx, vy))

    sp = spline_pts(raw_pts, 10, closed=False)
    draw_pts = part(sp, ease_io(u, 2))
    if len(draw_pts) > 1:
        if fill_area:
            area_pts = list(draw_pts) + [(draw_pts[-1][0], py0 + ph), (draw_pts[0][0], py0 + ph)]
            poly(ctx, area_pts)
            ctx.set_source(lin(0, py0, 0, py0 + ph, [(0, accent, 0.35), (1, accent, 0.02)]))
            ctx.fill()
        poly(ctx, draw_pts, False)
        stroke(ctx, accent, 14, 0.16, keep=True)
        stroke(ctx, accent, 5.5, 1.0)
        tip = draw_pts[-1]
        glow(ctx, tip[0], tip[1], 36, accent, 0.7)
        ell(ctx, tip[0], tip[1], 8, 8)
        fs(ctx, "#FFFFFF", accent, 3.5)
        idx_f = clamp(ease_io(u, 2)) * (n - 1)
        i0 = min(n - 2, int(idx_f))
        cur_val = lerp(values[i0], values[i0 + 1], idx_f - i0)
        text(ctx, fmt.format(cur_val), tip[0], tip[1] - 20, 26, accent, "mono", bold=True, align="center", shadow=("#000", 0, 2, 0.6))

    if labels:
        step = max(1, len(labels) // 6)
        for i in range(0, len(labels), step):
            lx = px0 + pw * i / max(1, len(labels) - 1)
            text(ctx, str(labels[i]), lx, py0 + ph + 32, 20, T["muted"], "mono", align="center")


def bar_chart(ctx, x, y, w, h, items, u=1.0, title=None, accent="#F5C242", theme="dark", fmt="{:,.0f}"):
    """Staggered animated bar chart. items = [('Label', value[, color]), ...]."""
    if u <= 0 or not items:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    rrect(ctx, x, y, w, h, 20)
    fill(ctx, T["card"], 0.94, keep=True)
    stroke(ctx, T["border"], 2.5)
    if title:
        text(ctx, title, x + 32, y + 50, 32, T["text"], "cond", bold=True, track=0.05, max_w=w - 64)

    pad_t = 84 if title else 38
    pad_b, pad_l, pad_r = 60, 44, 44
    cw, ch = w - pad_l - pad_r, h - pad_t - pad_b
    vmax = max(it[1] for it in items) * 1.15 or 1.0
    n = len(items)
    slot = cw / n
    bw = min(96, slot * 0.62)

    for i, it in enumerate(items):
        lab, val = it[0], it[1]
        col = it[2] if len(it) > 2 else accent
        bu = ease_out(stagger(u, i, n, 0.45), 3)
        bh = ch * (val / vmax) * bu
        bx = x + pad_l + i * slot + (slot - bw) / 2
        by = y + pad_t + ch - bh
        if bh > 2:
            rrect(ctx, bx, by, bw, bh, min(10, bw * 0.2))
            ctx.set_source(lin(bx, by, bx, by + bh, [(0, col, 1.0), (1, shade(col, -0.35), 0.95)]))
            ctx.fill()
            text(ctx, fmt.format(val * bu), bx + bw / 2, by - 12, 22, T["text"], "mono", bold=True, align="center", a=clamp(bu * 2))
        text(ctx, lab, bx + bw / 2, y + pad_t + ch + 32, 22, T["muted"], "cond", bold=True, align="center", max_w=slot - 8)


def progress_ring(ctx, cx, cy, r, frac, label, u=1.0, accent="#3FA7A0", sub=None, theme="dark"):
    """Thick rounded-cap animated circular progress indicator."""
    if u <= 0:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    e = ease_out(seg(u, 0.08, 1.0), 3)
    al = seg(u, 0, 0.2)
    ell(ctx, cx, cy, r, r)
    stroke(ctx, T["border"], r * 0.22, al)
    ctx.new_path()
    ctx.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + TAU * frac * e)
    stroke(ctx, accent, r * 0.22, al, cap="round")
    text(ctx, f"{frac * e * 100:.0f}%", cx, cy + r * 0.16, r * 0.46, T["text"], "display", bold=True, align="center", a=al)
    text(ctx, label, cx, cy + r + 52, 28, T["text"], "cond", bold=True, align="center", a=al, track=0.05)
    if sub:
        text(ctx, sub, cx, cy + r + 84, 21, T["muted"], "mono", align="center", a=seg(u, 0.4, 0.9))


def icon_badge(ctx, cx, cy, r, kind="bolt", accent="#F5C242", theme="dark"):
    """Clean vector icon inside a glowing circular badge: bolt | chart | globe | shield | rocket | check | play."""
    T = THEMES[theme] if isinstance(theme, str) else theme
    glow(ctx, cx, cy, r * 1.9, accent, 0.22)
    ell(ctx, cx, cy, r, r)
    fill(ctx, T["card"], 1.0, keep=True)
    stroke(ctx, accent, 3.0)
    s = r * 0.52
    if kind == "bolt":
        poly(ctx, [(cx + s * 0.15, cy - s), (cx - s * 0.45, cy + s * 0.08), (cx + s * 0.05, cy + s * 0.08),
                   (cx - s * 0.15, cy + s), (cx + s * 0.5, cy - s * 0.08), (cx - s * 0.02, cy - s * 0.08)])
        fill(ctx, accent)
    elif kind == "check":
        poly(ctx, [(cx - s * 0.55, cy + s * 0.05), (cx - s * 0.15, cy + s * 0.45), (cx + s * 0.6, cy - s * 0.45)], False)
        stroke(ctx, accent, max(4, s * 0.26))
    elif kind == "play":
        poly(ctx, [(cx - s * 0.35, cy - s * 0.52), (cx + s * 0.58, cy), (cx - s * 0.35, cy + s * 0.52)])
        fill(ctx, accent)
    elif kind == "chart":
        for i, h in enumerate((0.45, 0.85, 0.65)):
            bx = cx - s * 0.6 + i * s * 0.45
            ctx.rectangle(bx, cy + s * 0.55 - s * 1.1 * h, s * 0.3, s * 1.1 * h)
            fill(ctx, accent)
    elif kind == "shield":
        poly(ctx, spline_pts([(cx, cy - s * 0.7), (cx + s * 0.65, cy - s * 0.45), (cx + s * 0.5, cy + s * 0.35), (cx, cy + s * 0.75),
                              (cx - s * 0.5, cy + s * 0.35), (cx - s * 0.65, cy - s * 0.45)], 4, True))
        stroke(ctx, accent, 3.2)
    else:  # globe / circle
        ell(ctx, cx, cy, s * 0.65, s * 0.65)
        stroke(ctx, accent, 2.8)
        ell(ctx, cx, cy, s * 0.32, s * 0.65)
        stroke(ctx, accent, 2.0)
        ctx.move_to(cx - s * 0.65, cy)
        ctx.line_to(cx + s * 0.65, cy)
        stroke(ctx, accent, 2.0)


def callout_card(ctx, x, y, w, h, badge, title, body, u=1.0, accent="#F5C242", icon="bolt", theme="dark"):
    """Animated step/explainer card with badge, icon, title and wrapped description."""
    if u <= 0:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    e = back_out(seg(u, 0, 0.45), 1.4)
    al = clamp(seg(u, 0, 0.25))
    ctx.save()
    ctx.translate(x + w / 2, y + h / 2 + (1 - e) * 32)
    drop_shadow(ctx, -w / 2, -h / 2, w, h, 20, 24, 0.35 * al, 14)
    rrect(ctx, -w / 2, -h / 2, w, h, 20)
    fill(ctx, T["card"], 0.96 * al, keep=True)
    stroke(ctx, T["border"], 2.5, al)
    ctx.translate(-w / 2, -h / 2)
    icon_badge(ctx, 58, 58, 28, icon, accent, theme)
    if badge:
        text(ctx, badge, 104, 52, 22, accent, "mono", bold=True, track=0.08, a=al)
    text(ctx, title, 104, 86, 34, T["text"], "cond", bold=True, a=al, max_w=w - 130)
    text_block(ctx, body, 32, 138, w - 64, 26, T["muted"], "sans", lh=1.35, u=seg(u, 0.2, 0.85), a=al)
    ctx.restore()


def checklist_card(ctx, x, y, w, items, u=1.0, accent="#3FA7A0", theme="dark", title=None):
    """Staggered animated checklist card."""
    if u <= 0 or not items:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    row_h = 68
    pad_t = 92 if title else 38
    h = pad_t + len(items) * row_h + 26
    rrect(ctx, x, y, w, h, 20)
    fill(ctx, T["card"], 0.95, keep=True)
    stroke(ctx, T["border"], 2.5)
    if title:
        text(ctx, title, x + 32, y + 54, 34, T["text"], "cond", bold=True, max_w=w - 64)
    for i, item in enumerate(items):
        iu = stagger(u, i, len(items), 0.55)
        if iu <= 0:
            continue
        iy = y + pad_t + i * row_h + 24
        k = max(0.05, back_out(seg(iu, 0, 0.5), 1.8))
        ctx.save()
        ctx.translate(x + 52, iy)
        ctx.scale(k, k)
        ell(ctx, 0, 0, 18, 18)
        fill(ctx, accent, 0.2, keep=True)
        stroke(ctx, accent, 2.5)
        poly(ctx, [(-8, 1), (-2, 7), (9, -6)], False)
        stroke(ctx, accent, 3.2)
        ctx.restore()
        text(ctx, item, x + 88, iy + 10, 28, T["text"], "sans", a=clamp(iu * 2), max_w=w - 116)


def comparison_split(ctx, left_title, left_items, right_title, right_items, u=1.0, left_col="#E8735A", right_col="#3FA7A0", theme="dark"):
    """Responsive VS comparison: left-vs-right on 16:9, stacked top-vs-bottom on 9:16 Shorts."""
    W, H = _C.W, _C.H
    x0, y0, x1, y1 = _C.safe_rect()
    uw, uh = x1 - x0, y1 - y0
    if _C.is_vertical():
        ch = (uh - 40) / 2
        checklist_card(ctx, x0, y0, uw, left_items, seg(u, 0, 0.65), left_col, theme, title=left_title)
        checklist_card(ctx, x0, y0 + ch + 40, uw, right_items, seg(u, 0.25, 1.0), right_col, theme, title=right_title)
    else:
        cw = (uw - 60) / 2
        checklist_card(ctx, x0, y0 + 60, cw, left_items, seg(u, 0, 0.65), left_col, theme, title=left_title)
        checklist_card(ctx, x0 + cw + 60, y0 + 60, cw, right_items, seg(u, 0.25, 1.0), right_col, theme, title=right_title)


def lower_third(ctx, title, sub, t, t0=0.0, dur=4.0, accent="#F5C242", x=None, y=None, theme="dark"):
    """Broadcast-style animated YouTube lower-third badge."""
    d = t - t0
    if d < 0 or d > dur:
        return
    T = THEMES[theme] if isinstance(theme, str) else theme
    enter = ease_out(seg(d, 0, 0.35), 3)
    leave = 1 - ease_in(seg(d, dur - 0.35, dur), 2.5)
    u = enter * leave
    if u <= 0:
        return
    lx = (72 if not _C.is_vertical() else 60) if x is None else x
    ly = (_C.H - 180 if not _C.is_vertical() else _C.H * 0.62) if y is None else y
    tw = max(text_w(ctx, title, "cond", 36, bold=True), text_w(ctx, sub or "", "mono", 22)) + 64
    ctx.save()
    ctx.rectangle(lx, ly - 50, tw * u, 108)
    ctx.clip()
    rrect(ctx, lx, ly - 44, tw, 96, 12)
    fill(ctx, T["card"], 0.94 * u, keep=True)
    stroke(ctx, T["border"], 2, u)
    ctx.rectangle(lx, ly - 44, 8, 96)
    fill(ctx, accent, u)
    text(ctx, title, lx + 26, ly - 2, 36, T["text"], "cond", bold=True, a=u)
    if sub:
        text(ctx, sub, lx + 26, ly + 32, 22, accent, "mono", a=u * 0.92)
    ctx.restore()
