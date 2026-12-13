# SCSS Compiler

Initial idea and inspiration by [@sfdrummer](http://www.twitter.com/sfdrummer), with development help from [@kakersuk](https://github.com/KakersUK).

SCSS Compiler converts selected SCSS to CSS in Sublime Text 3 and 4.
Install Ruby and the `sass` gem to provide the `scss` command.

### Usage
Select the SCSS, right-click and open **Compile to CSS**. Choose **Compile selected SCSS** or **Compile selected SCSS (minify)** to replace the selection with CSS.

---
# Installation on Linux & OS X 

Open a Terminal window and run the following command:
```
sudo gem install sass
```
This script assumes that the `scss` binary is installed in the following location: `/usr/local/bin`.

# Installation on Windows

Download and install the [Ruby installer](https://rubyinstaller.org/).

**Ensure the "Add Ruby executables to your PATH" is enabled during the installation process.**

Open an Admin Command or PowerShell window and run the following command:
```
gem install sass
```
