# Style 5 - Motion Graphics & YouTube Explainers

Modern vector motion graphics for YouTube explainers, tech breakdowns, data stories, and vertical Shorts/Reels: kinetic masked typography, animated spline line charts, staggered bar charts, progress rings, icon callout cards, checklists, comparison splits, and broadcast lower thirds. Module: `from techcm import motion as mt`. Worked examples: `examples/motion_youtube_demo.py` (16:9) and `examples/shorts_vertical_demo.py` (9:16). Finish preset: `Film(finish="motion")`.

## Themes

`dark` (deep navy), `slate`, `cream` (warm editorial), `emerald`, `crimson`.

## Functions

- `backdrop(ctx, t, theme="dark", grid=True, accent="#38BDF8", particles=True, cam_x=0.0)` — animated gradient, grid, ambient light glow, and floating dust particles.
- `kinetic_title(ctx, lines, t, t0=0.0, accent="#F5C242", sub=None, theme="dark", y=None, size=None, underline_line=None)` — masked line-by-line slide-up typography with optional accent underline brush. Adapts automatically to 16:9 and 9:16 widths.
- `stat_card(ctx, x, y, w, h, label, v0, v1, u=1.0, fmt="{:,.0f}", unit=None, accent="#F5C242", theme="dark", delta=None)` — spring-popping KPI card with rolling counter and optional delta badge (`"+64%"`).
- `line_chart(ctx, x, y, w, h, values, u=1.0, labels=None, title=None, accent="#00E5FF", fill_area=True, theme="dark", fmt="{:,.0f}")` — self-drawing smooth Catmull-Rom spline with glowing area fill and riding value badge.
- `bar_chart(ctx, x, y, w, h, items, u=1.0, title=None, accent="#F5C242", theme="dark", fmt="{:,.0f}")` — staggered spring-animated bars (`[("Label", value[, color]), ...]`).
- `progress_ring(ctx, cx, cy, r, frac, label, u=1.0, accent="#3FA7A0", sub=None, theme="dark")` — rounded-cap circular progress gauge.
- `callout_card(ctx, x, y, w, h, badge, title, body, u=1.0, accent="#F5C242", icon="bolt", theme="dark")` — feature/step card with vector icon badge (`bolt | chart | globe | shield | check | play`).
- `checklist_card(ctx, x, y, w, items, u=1.0, accent="#3FA7A0", theme="dark", title=None)` — staggered checkmark items.
- `comparison_split(ctx, left_title, left_items, right_title, right_items, u=1.0, left_col="#E8735A", right_col="#3FA7A0", theme="dark")` — automatically lays out side-by-side on 16:9 and top-vs-bottom on 9:16 Shorts.
- `lower_third(ctx, title, sub, t, t0=0.0, dur=4.0, accent="#F5C242", x=None, y=None, theme="dark")` — animated YouTube lower-third banner.

## Vertical Shorts layout tips

- Use `safe_rect()` from `techcm.core` so cards stay clear of the top notch (top 11.5%) and bottom/right Shorts UI controls (bottom 22%, right 12%).
- Place animated captions at `y_frac=0.69` (`film.captions(T, style="pop", y_frac=0.69)`), keeping faces/charts above `y = 0.64 * H`.
- Use `whip_up`, `slide_up`, `zoom_in`, `glitch`, or `ink_wipe` transitions at `td=0.35..0.45`.
