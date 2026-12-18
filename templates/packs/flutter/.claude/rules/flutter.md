---
paths:
  - "**/*.dart"
  - "**/pubspec.yaml"
---

# Flutter and Dart

- Load `flutter:flutter-ux` for screen design and `flutter:flutter-engineering` for code, tests and CI.
- Business rules go in plain Dart with no Flutter import.
- Check `mounted` after every `await` before using `context` or `setState`.
- Analyzer warnings fail the build. Don't silence one without a comment saying why.
