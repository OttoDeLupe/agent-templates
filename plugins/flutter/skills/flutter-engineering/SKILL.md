---
name: flutter-engineering
description: Flutter and Dart guidance for implementing, testing, profiling and building. Use when writing or testing Dart code or setting up a Flutter CI pipeline.
---

# Engineering for Flutter and Dart

Check `flutter --version`, `pubspec.yaml` and `analysis_options.yaml` first. Follow the project's existing architecture and state management. Confirm APIs at docs.flutter.dev or api.flutter.dev when unsure, as they change between releases.

## Code
- Widgets render state and forward events. Business rules live in plain Dart that imports no Flutter library.
- Pass dependencies through constructors. Wrap plugins and platform channels behind your own interface.
- Check `mounted` (or `context.mounted`) after every `await` before using state or context. Dispose controllers, focus nodes, timers and subscriptions.
- Use `const` constructors, builder lists for long content, and no heavy work in `build`. Move long computation to an isolate.
- Make states explicit with sealed classes and exhaustive `switch`. Avoid `dynamic` and `!`.
- Money: an exact-decimal or minor-unit type, formatted only at the edge with `intl`.

## Tests
- **Unit:** plain Dart rules. Inject the clock, e.g. `package:clock`.
- **Widget:** find by text, label or key as a user would. Test the narrowest supported size and large text, since overflow fails a widget test. Use `pumpAndSettle` only when animations end.
- **Golden:** few, for stable visuals, generated on one fixed platform.
- **Integration:** `integration_test` for critical journeys, with a real database and faked network.
- **Accessibility:** `meetsGuideline` checks for contrast, tap target and labels.
- **Performance:** measure in profile mode on a real device, never in debug. Report build and raster frame times, start-up time and memory, at the data size in the requirements.

## Checks and CI
- `scripts/check.sh`: `dart format --output=none --set-exit-if-changed .`, then `flutter analyze`, then `flutter test`.
- Commit `pubspec.lock` for applications and use `flutter pub get --enforce-lockfile` in CI. Pin the Flutter version.
- Each desktop target needs its own host system; iOS and macOS need macOS. Sign in CI from its secret store only.
- Release builds: `--obfuscate --split-debug-info=<dir>`, with the symbols kept for each version.
