---
name: flutter-ux
description: Flutter-specific UX guidance for layouts, adaptive design, theming, input and accessibility. Use when designing or reviewing screens for a Flutter app.
---

# UX for Flutter

Check the project's Flutter version and design library first (`flutter --version`, `pubspec.yaml`, the theme code). Flutter's widget libraries and APIs change between releases, so confirm current behaviour at docs.flutter.dev rather than from memory.

- **Design in logical pixels with constraints, not fixed positions.** State minimum width, what grows, what scrolls, and what happens at 200 % text size.
- **Adapt to space, not device name.** Give the window-width breakpoints and what changes at each. A resized desktop window must pass through all of them.
- **Adapt to input.** Touch: targets of at least 48×48. Desktop: hover, right-click, focus ring, Tab order, shortcuts, and denser rows. Specify Enter and Esc for every form and dialog.
- **Name the widgets.** In `ux.md` map each mockup element to an existing project widget, else a standard Flutter one, else "new widget" with the reason.
- **Take colours, text styles and spacing from the theme** by role name, in light and dark if the app has both. No one-off values.
- **Platform conventions:** back gesture, date pickers, menus, scrollbars and window close behave as each platform's users expect. Note intended differences.
- **Semantics:** give labels for icon-only buttons and charts, the reading order, and which changes are announced to screen readers.
- **Motion:** say what it explains, keep it brief, and respect the reduced-motion setting.
- **Text:** allow about 30 % expansion for translation. Show number, currency and date formats by locale.
- **HTML mockups stand in for Flutter.** Set the page to the logical sizes you design for, and avoid effects Flutter can't reproduce reasonably.
