import os
import sys
import unittest
from queue import Queue
from types import ModuleType
from unittest.mock import Mock, call, patch

sublime_plugin = ModuleType("sublime_plugin")
sublime_plugin.TextCommand = object
with patch.dict(sys.modules, {"sublime": ModuleType("sublime"), "sublime_plugin": sublime_plugin}):
    import scsscompile


def region(a, b):
    r = Mock()
    r.begin.return_value, r.end.return_value = a, b
    r.size.return_value = b - a
    r.empty.return_value = a == b
    return r


class CompileCommandTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock()
        self.api.Region.side_effect = lambda a, b: (a, b)
        self.settings = {"compiler_path": "/custom path/scss"}
        self.api.load_settings.return_value = self.settings
        self.callbacks = Queue()
        self.api.set_timeout.side_effect = lambda fn, delay: self.callbacks.put(fn)
        self.start_patch(patch.object(scsscompile, "sublime", self.api))
        self.popen = self.start_patch(patch.object(scsscompile, "Popen"))
        self.compiler = Mock()
        self.popen.side_effect = self.launch
        self.inputs = []
        self.compiler.returncode = 0
        self.output = (b"css", b"")
        self.view = Mock()
        self.view.is_read_only.return_value = False
        self.view.is_valid.return_value = True
        self.view.change_count.return_value = 1
        self.view.file_name.return_value = None
        self.view.sel.return_value = [region(0, 5)]
        self.view.substr.return_value = "input"
        self.command = scsscompile.ScsscompileCommand()
        self.apply = scsscompile.ScssApplyCommand()
        self.command.view = self.apply.view = self.view
        self.edit = object()
        self.view.run_command.side_effect = self.apply_results
        self.addCleanup(scsscompile.plugin_unloaded)

    def launch(self, args, stdin, stdout, stderr, env):
        self.inputs.append(stdin.read())
        data, errors = self.output
        stdout.write(data)
        stderr.write(errors)
        return self.compiler

    def start_patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def apply_results(self, name):
        self.assertEqual(name, "scss_apply")
        self.apply.run(self.edit)

    def compile(self, minify=False):
        self.command.run(object(), minify=minify)
        self.callbacks.get(timeout=5)()

    def test_empty_and_read_only(self):
        for regions in ([], [region(0, 0), region(4, 4)]):
            self.view.sel.return_value = regions
            self.assertFalse(self.command.is_enabled(minify=True))
            self.command.run(object())
        self.view.sel.return_value = [region(0, 2)]
        self.view.is_read_only.return_value = True
        self.command.run(object())
        self.view.substr.assert_not_called()
        self.popen.assert_not_called()

    def test_native_minification(self):
        css = '.a .b{content:"a b";margin:1px 2px}'
        self.output = ((css + "\r\n").encode(), b"")
        self.compile(True)
        self.assertEqual(self.popen.call_args[0][0],
                         ["/custom path/scss", "--style", "compressed"])
        self.assertEqual(self.inputs, [b"input"])
        self.compiler.wait.assert_called_once_with(timeout=30)
        self.view.replace.assert_called_once_with(self.edit, (0, 5), css)

    def test_utf8_and_warnings(self):
        self.view.file_name.return_value = "/project/styles/app.scss"
        for ending in ("", "\n", "\r\n"):
            css = '.a::after { content: "é→"; }' + ending
            self.output = (css.encode(), b"Warning")
            self.compile()
            self.view.replace.assert_called_once_with(self.edit, (0, 5), css)
            self.view.replace.reset_mock()
        self.assertEqual(self.popen.call_args[1]["env"]["SASS_PATH"].split(os.pathsep)[0],
                         "/project/styles")
        self.api.error_message.assert_not_called()

    def test_multiple_selections_reverse_order_and_fresh_edit(self):
        self.view.sel.return_value = [region(0, 1), region(2, 2), region(3, 7)]
        self.view.substr.side_effect = ["a", "bbbb"]
        def echo(args, stdin, stdout, stderr, env):
            stdout.write({b"a": b"longer", b"bbbb": b"x"}[stdin.read()])
            return self.compiler
        self.popen.side_effect = echo
        self.command.run(object())
        finish = self.callbacks.get(timeout=5)
        self.view.replace.assert_not_called()
        self.command.run(object())
        self.assertEqual(self.popen.call_count, 2)
        finish()
        self.assertEqual(self.view.replace.call_args_list, [
            call(self.edit, (3, 7), "x"), call(self.edit, (0, 1), "longer")])

    def test_failed_batch_is_atomic(self):
        self.view.sel.return_value = [region(0, 1), region(3, 7), region(8, 12)]
        def fail_second(*args, **kwargs):
            if self.inputs:
                self.compiler.returncode = 1
                self.output = (b"", b"Syntax error\n")
            return self.launch(*args, **kwargs)
        self.popen.side_effect = fail_second
        self.compile(True)
        self.api.error_message.assert_called_once_with("SCSS Compiler: Syntax error")
        self.view.replace.assert_not_called()

    def test_empty_diagnostic_and_bad_encoding(self):
        for code, output, message in [(1, b"", "exit code 1"), (0, b"\xff", "UTF-8")]:
            self.compiler.returncode = code
            self.output = (output, b"")
            self.compile()
            self.assertIn(message, self.api.error_message.call_args[0][0])
        self.view.replace.assert_not_called()

    def test_missing_compiler(self):
        self.popen.side_effect = FileNotFoundError("missing")
        self.compile()
        self.assertIn("compiler_path", self.api.error_message.call_args[0][0])
        self.view.replace.assert_not_called()

    def test_timeout_kills_and_reaps(self):
        self.compiler.poll.return_value = None
        self.compiler.wait.side_effect = [scsscompile.TimeoutExpired("scss", 1), 0]
        self.settings["timeout"] = 1
        with patch.object(sys, "platform", "linux"):
            self.compile()
        self.compiler.kill.assert_called_once()
        self.assertEqual(self.compiler.wait.call_count, 2)
        self.assertIn("timed out", self.api.error_message.call_args[0][0])
        self.view.replace.assert_not_called()

    def test_invalid_settings(self):
        for name, value in [("timeout", 0), ("timeout", "10"), ("max_output_bytes", -1),
                            ("max_selection_size", False)]:
            self.settings[name] = value
            self.command.run(object())
            del self.settings[name]
        self.assertEqual(self.api.error_message.call_count, 4)
        self.popen.assert_not_called()

    def test_unload_stops_running_compiler(self):
        from threading import Event
        started, stopped = Event(), Event()
        self.compiler.poll.return_value = None
        self.compiler.kill.side_effect = stopped.set

        def wait(timeout):
            started.set()
            stopped.wait(3)

        self.compiler.wait.side_effect = wait
        with patch.object(sys, "platform", "linux"):
            self.command.run(object())
            self.assertTrue(started.wait(2))
            scsscompile.plugin_unloaded()
            self.assertTrue(stopped.wait(2))
        self.view.run_command.assert_not_called()

    def test_output_budget_is_shared(self):
        self.settings["max_output_bytes"] = 5
        self.view.sel.return_value = [region(0, 1), region(3, 7)]
        self.compile()
        self.assertIn("max_output_bytes", self.api.error_message.call_args[0][0])
        self.view.replace.assert_not_called()

    def test_real_subprocess(self):
        import subprocess
        self.popen.side_effect = subprocess.Popen
        job = scsscompile.CompileJob(self.view)
        echo = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"]
        self.assertEqual(job.compile_one(echo, "é", 5, 5), ("é", 3))
        slow = [sys.executable, "-c", "import time; time.sleep(10)"]
        with self.assertRaisesRegex(RuntimeError, "timed out"):
            job.compile_one(slow, "", 0.1, 5)

    def test_stale_results(self):
        for attr, value in [("change_count", 2), ("is_valid", False), ("is_read_only", True)]:
            method = getattr(self.view, attr)
            original = method.return_value
            self.command.run(object())
            finish = self.callbacks.get(timeout=5)
            method.return_value = value
            finish()
            method.return_value = original
        self.view.run_command.assert_not_called()

    def test_unload_discards_queued_callback(self):
        self.command.run(object())
        finish = self.callbacks.get(timeout=5)
        scsscompile.plugin_unloaded()
        finish()
        self.view.run_command.assert_not_called()

    def test_limits_and_binary(self):
        self.settings["max_selection_size"] = 4
        self.command.run(object())
        self.view.substr.assert_not_called()
        self.settings["max_selection_size"] = 5
        self.view.substr.return_value = "a\x00b"
        self.compile()
        self.popen.assert_not_called()
        self.assertEqual(self.api.error_message.call_count, 2)

    @unittest.skipUnless(os.environ.get("TEST_WITH_RUBY_SASS") == "1", "requires Ruby Sass")
    def test_compile_with_ruby_sass(self):
        import subprocess
        self.settings.clear()
        self.popen.side_effect = subprocess.Popen
        self.view.substr.return_value = "$size: 2px; .outer { .inner { width: $size; } }"
        self.compile()
        css = self.view.replace.call_args[0][-1]
        self.assertEqual(" ".join(css.split()), ".outer .inner { width: 2px; }")
        self.compile(True)
        self.assertEqual(self.view.replace.call_args[0][-1], ".outer .inner{width:2px}")
