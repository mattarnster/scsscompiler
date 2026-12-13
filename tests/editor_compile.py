import sublime
from unittesting import DeferrableTestCase


class EditorCompileTests(DeferrableTestCase):
    def setUp(self):
        super().setUp()
        self.view = sublime.active_window().new_file()
        self.view.set_scratch(True)
        self.addCleanup(self.view.window().run_command, "close_file")
        self.source = "$size: 2px; .box { width: $size; }"
        self.view.run_command("append", {"characters": self.source})
        self.view.run_command("select_all")

    def text(self):
        return self.view.substr(sublime.Region(0, self.view.size()))

    def compile_selection(self, **args):
        revision = self.view.change_count()
        self.view.run_command("scsscompile", args)
        yield {
            "condition": lambda: True if self.view.change_count() != revision else None,
            "timeout": 10000,
            "timeout_message": "SCSS Compiler did not replace the selection"
        }
        return self.text()

    def test_compile(self):
        css = yield from self.compile_selection()
        self.assertEqual(" ".join(css.split()), ".box { width: 2px; }")

    def test_minify(self):
        css = yield from self.compile_selection(minify=True)
        self.assertEqual(css, ".box{width:2px}")

    def test_multiple_selections_and_undo(self):
        other = '.parent .child { content: "a b"; }'
        self.view.run_command("append", {"characters": "\n" + other})
        end = len(self.source)
        self.view.sel().clear()
        self.view.sel().add(sublime.Region(0, end))
        self.view.sel().add(sublime.Region(end + 1, self.view.size()))
        css = yield from self.compile_selection(minify=True)
        self.assertEqual(css, '.box{width:2px}\n.parent .child{content:"a b"}')
        self.view.run_command("undo")
        self.assertEqual(self.text(), self.source + "\n" + other)
