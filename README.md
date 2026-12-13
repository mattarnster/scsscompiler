# SCSS Compiler

Initial idea and inspiration by [@sfdrummer](http://www.twitter.com/sfdrummer), with development help from [@kakersuk](https://github.com/KakersUK).

SCSS Compiler converts selected SCSS to CSS in Sublime Text 3 and 4.
Install Ruby and the `sass` gem to provide the `scss` command.

### Usage
Select the SCSS, right-click and open **Compile to CSS**. Choose **Compile selected SCSS** or **Compile selected SCSS (minify)** to replace the selection with CSS.

Compilation runs in the background. Each non-empty selection compiles independently, and all replacements share one undo step. If any selection fails, the whole batch stays unchanged. Editing the buffer while compilation runs discards the results. Unsaved buffers work too. For saved files, the plugin adds the file's directory to the Sass import search path.

### Settings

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

---
# Installation on Linux & OS X

Open a Terminal window and run the following command:
```
sudo gem install sass
```
The plugin searches PATH for `scss` and falls back to `/usr/local/bin/scss`.

# Installation on Windows

Download and install the [Ruby installer](https://rubyinstaller.org/).

**Ensure the "Add Ruby executables to your PATH" is enabled during the installation process.**

Open an Admin Command or PowerShell window and run the following command:
```
gem install sass
```
