# Changelog

## 2.0.0 (unreleased)

### Changed

- Compilation runs in the background. Editing the buffer or closing the view discards pending results.
- Multiple selections now succeed or fail together. A single undo restores the original text.
- Minification uses Ruby Sass's compressed output, preserving meaningful whitespace and rules between comments.

### Added

- Configure the compiler path, timeout and input and output limits in [package settings](README.md#settings).
- The plugin searches PATH for Ruby Sass and includes the saved file's directory when resolving imports.

### Fixed

- Compiler failures, timeouts and invalid UTF-8 output leave the original SCSS intact.
- Compiled CSS preserves Unicode characters, escapes and trailing characters.

## 1.1.1

- Added setup instructions for new Package Control installations.

## 1.1.0

- Added Windows support, a minification option and Package Control upgrade messages.

## 1.0.1

- Updated the default compiler path to `/usr/local/bin/scss` and revised installation instructions.

## 1.0.0

- Initial release with selection-based SCSS compilation.
