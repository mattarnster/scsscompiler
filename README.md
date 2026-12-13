# SCSS Compiler

Compile selected SCSS to CSS in Sublime Text 3 and 4, including unsaved buffers.

## What's new in 2.0.0

Compilation runs in the background. Minification now uses Ruby Sass's compressed output, preserving meaningful spaces in selectors, strings and property values. You can also configure the compiler path, timeout and size limits.

**Upgrading from 1.x?** If one selection fails, the plugin leaves every selection unchanged. Your existing `scsscompile` key bindings still work. See the [changelog](CHANGELOG.md) for details.

## Installation

1. Install **SCSS Compiler** through Package Control.
2. Install Ruby and RubyGems. On Linux and macOS, use your package manager or Ruby version manager. On Windows, use [RubyInstaller](https://rubyinstaller.org/) and enable **Add Ruby executables to your PATH**.
3. Open a new terminal or PowerShell window and install [Ruby Sass 3.7.4](https://rubygems.org/gems/sass/versions/3.7.4) for your user account.

```sh
gem install --user-install sass --version 3.7.4 --no-document
```

This plugin uses the legacy Ruby Sass `scss` command. Dart Sass's `sass` command has a different interface.

If Sublime cannot find the compiler, run this command to locate the user gem executable directory.

```sh
ruby -rrubygems -e "puts File.join(Gem.user_dir, 'bin')"
```

Set [`compiler_path`](#settings) to the full path of `scss` in that directory, or `scss.bat` on Windows. Use forward slashes in Windows paths. With the default settings, the plugin searches Sublime's PATH and falls back to `/usr/local/bin/scss` on Linux and macOS.

## Usage

Select the SCSS, right-click and open **Compile to CSS**. Choose **Compile selected SCSS** or **Compile selected SCSS (minify)**.

Each non-empty selection compiles separately. The plugin applies all results together so you can undo them in one step. If you edit the buffer while compilation runs, the plugin discards the results. For saved files, it adds the file's directory to the Sass import search path.

## Settings

Use **Preferences → Browse Packages** and create `User/SCSSCompiler.sublime-settings` to override these defaults.

```json
{
    "compiler_path": "",
    "timeout": 30,
    "max_selection_size": 2000000,
    "max_output_bytes": 16000000
}
```

- Set `compiler_path` to the full path of the Ruby Sass `scss` executable or `scss.bat` if Sublime cannot find it on its PATH.
- `timeout` is the number of seconds allowed per selection.
- `max_selection_size` limits the combined size of all selections in Sublime buffer points.
- `max_output_bytes` limits the combined UTF-8 CSS output accepted for one batch. The compiler uses temporary files for input, output and diagnostics. The plugin checks output size after each process exits.

## Credits

Initial idea and inspiration by [@sfdrummer](http://www.twitter.com/sfdrummer), with development help from [@kakersuk](https://github.com/KakersUK).
