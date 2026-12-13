import os
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch


sublime_plugin = ModuleType("sublime_plugin")
sublime_plugin.TextCommand = object
with patch.dict(sys.modules, {"sublime": ModuleType("sublime"), "sublime_plugin": sublime_plugin}):
    import scsscompile


class CompileCommandTests(unittest.TestCase):
    def setUp(self):
        self.command = scsscompile.scsscompileCommand()
        self.view = self.command.view = Mock()
        self.region = Mock()
        self.region.empty.return_value = False
        self.view.sel.return_value = [self.region]
        self.edit = object()

    @patch.object(scsscompile, "Popen")
    def test_empty_selection(self, popen):
        self.region.empty.return_value = True
        self.command.run(self.edit)
        popen.assert_not_called()
        self.view.replace.assert_not_called()

    @patch.object(scsscompile, "Popen")
    def test_minified_selection(self, popen):
        self.view.substr.return_value = ".box { width: 2px; }"
        compiler = popen.return_value
        compiler.returncode = 0
        compiler.communicate.return_value = (b".box {\n  width: 2px; }\n", b"")
        self.command.run(self.edit, minify=True)
        compiler.communicate.assert_called_once_with(input=b".box { width: 2px; }")
        self.view.replace.assert_called_once_with(self.edit, self.region, ".box{width:2px}")

    @patch.object(scsscompile, "Popen")
    def test_preserves_utf8_compiler_output(self, popen):
        css = r'.a::after { content: "é→\n"; }'
        self.view.substr.return_value = css
        compiler = popen.return_value
        compiler.returncode = 0
        for ending in ("", "\n", "\r\n"):
            with self.subTest(ending=ending):
                self.view.replace.reset_mock()
                output = css + ending
                compiler.communicate.return_value = (output.encode("utf-8"), b"")
                self.command.run(self.edit)
                self.view.replace.assert_called_once_with(self.edit, self.region, output)

    @patch.object(scsscompile.sublime, "error_message", create=True)
    @patch.object(scsscompile, "Popen")
    def test_failed_compile_preserves_source(self, popen, error_message):
        self.view.substr.return_value = ".a { color: $undefined; "
        compiler = popen.return_value
        compiler.returncode = 1
        for minify in (False, True):
            for stderr, expected in [(b"Syntax error\n", "Syntax error"),
                                     (b"", "SCSS compilation failed (exit code 1).")]:
                with self.subTest(minify=minify, stderr=stderr):
                    compiler.communicate.return_value = (b"", stderr)
                    self.command.run(self.edit, minify=minify)
                    error_message.assert_called_once_with(expected)
                    error_message.reset_mock()
                    self.view.replace.assert_not_called()

    @patch.object(scsscompile.sublime, "error_message", create=True)
    @patch.object(scsscompile, "Popen")
    def test_success_with_warning_applies_css(self, popen, error_message):
        self.view.substr.return_value = "$c: red; .a { color: $c; }"
        compiler = popen.return_value
        compiler.returncode = 0
        compiler.communicate.return_value = (b".a { color: red; }\n", b"Warning\n")
        self.command.run(self.edit)
        self.view.replace.assert_called_once_with(self.edit, self.region, ".a { color: red; }\n")
        error_message.assert_not_called()

    @unittest.skipUnless(os.environ.get("TEST_WITH_RUBY_SASS") == "1", "requires Ruby Sass")
    def test_compile_with_ruby_sass(self):
        self.view.substr.return_value = "$size: 2px; .outer { .inner { width: $size; } }"
        self.command.run(self.edit)
        self.view.replace.assert_called_once()
        edit, region, css = self.view.replace.call_args.args
        self.assertEqual((edit, region), (self.edit, self.region))
        self.assertEqual(" ".join(css.split()), ".outer .inner { width: 2px; }")
