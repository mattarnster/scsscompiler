import unittest

import sublime


class EditorCompileTests(unittest.TestCase):
    def setUp(self):
        self.view = sublime.active_window().new_file()
        self.view.set_scratch(True)
        self.addCleanup(self.view.window().run_command, "close_file")
        source = "$size: 2px; .box { width: $size; }"
        self.view.run_command("append", {"characters": source})
        self.view.run_command("select_all")

    def compile_selection(self, args):
        self.view.run_command("scsscompile", args)
        return self.view.substr(sublime.Region(0, self.view.size()))

    def test_compile(self):
        css = self.compile_selection({})
        self.assertEqual(" ".join(css.split()), ".box { width: 2px; }")

    def test_minify(self):
        self.assertEqual(self.compile_selection({"minify": True}), ".box{width:2px}")
