# Design

<!-- impeccable:design-schema 1 -->

## Palette

- Ground: `#050914`, `#070d1b`
- Surface: `#091226`, `rgba(10,18,38,0.82)`
- Primary signal: `#52d9f5`
- Secondary signal: `#387bff`
- Violet support: `#8b5cf6`
- Text: `#eef6ff`
- Muted text: `#98a9bf`
- Success: `#57e0c3`
- Warning: amber utility colors
- Danger: red utility colors

## Typography

- Interface and display: system sans stack, with a restrained Inter-compatible hierarchy.
- Display weight: 760.
- Display tracking: `-0.045em`.
- Body line height: approximately `1.65`.
- Labels use small uppercase tracking for operational status only.

## Components

- Cards use an 12px radius, a 1px low-opacity border, and no decorative shadow.
- Primary actions use a cyan fill with dark text.
- Secondary actions use a bordered dark surface.
- App navigation is a compact horizontal control strip.
- Data surfaces use real borders, restrained tint, and semantic text colors.
- The landing signal visualization is a CSS technical scene with orbit lines and evidence nodes.

## Motion

- Motion is limited to purposeful hover changes and restrained live-status indicators.
- Reduced-motion users receive no transition or animation.

## Layout

- Desktop landing: 1180px content measure, two-column first viewport.
- Modules: one continuous 3-column evidence surface.
- App shell: sticky header, compact navigation, 1180px content measure.
- Mobile: single-column stacking and horizontally scrollable app navigation.
