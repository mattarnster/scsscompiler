import math
import os
import shutil
import sys
import threading
from subprocess import DEVNULL, Popen, TimeoutExpired
from tempfile import TemporaryFile

import sublime
import sublime_plugin


# Only the main thread accesses this registry. Cloned views share a buffer.
_jobs = {}


def plugin_unloaded():
    for job in list(_jobs.values()):
        job.cancel()
    _jobs.clear()


def resolve_compiler(path):
    if path:
        if not isinstance(path, str):
            raise ValueError("compiler_path must be a string.")
        return os.path.expanduser(path)
    if sys.platform == "win32":
        return shutil.which("scss.bat") or "scss.bat"
    return shutil.which("scss") or "/usr/local/bin/scss"


def stop_process(process):
    if process.poll() is not None:
        return
    # The Windows gem launcher is a batch file with a Ruby child.
    if sys.platform == "win32":
        try:
            killer = Popen(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                           stdout=DEVNULL, stderr=DEVNULL)
            try:
                killer.wait(timeout=5)
            except TimeoutExpired:
                killer.kill()
                killer.wait()
        except OSError:
            pass
    try:
        process.kill()
    except ProcessLookupError:
        pass


class CompileJob:
    def __init__(self, view):
        self.view = view
        self.buffer_id = view.buffer_id()
        self.revision = view.change_count()
        self.directory = os.path.dirname(view.file_name() or "")
        self.results = None
        self.process = None
        self.cancelled = False

    def cancel(self):
        self.cancelled = True
        process = self.process
        if process is not None:
            threading.Thread(target=stop_process, args=(process,), daemon=True).start()

    def compile_one(self, args, source, timeout, remaining):
        # Keep expanding CSS and diagnostics out of the plugin host's heap.
        with TemporaryFile() as stdin, TemporaryFile() as stdout, TemporaryFile() as stderr:
            stdin.write(source.encode("utf-8"))
            stdin.seek(0)
            # Keep project paths off the Windows batch command line.
            env = None
            if self.directory:
                env = os.environ.copy()
                paths = [self.directory, env.get("SASS_PATH")]
                env["SASS_PATH"] = os.pathsep.join(filter(None, paths))
            try:
                process = Popen(args, stdout=stdout, stdin=stdin, stderr=stderr, env=env)
            except OSError as exc:
                raise RuntimeError("Check your Ruby Sass installation and compiler_path.\n{}".format(exc))
            self.process = process
            try:
                if self.cancelled:
                    stop_process(process)
                process.wait(timeout=timeout)
            except TimeoutExpired:
                stop_process(process)
                process.wait()
                raise RuntimeError("Compilation timed out after {} seconds.".format(timeout))
            finally:
                self.process = None

            if process.returncode:
                stderr.seek(0)
                message = stderr.read(4096).decode("utf-8", errors="replace").strip()
                raise RuntimeError(message or "Compilation failed (exit code {}).".format(
                    process.returncode))
            if stdout.seek(0, os.SEEK_END) > remaining:
                raise RuntimeError("Generated CSS exceeds max_output_bytes.")
            stdout.seek(0)
            output = stdout.read()
        try:
            return output.decode("utf-8"), remaining - len(output)
        except UnicodeDecodeError:
            raise RuntimeError("Compiler output is not valid UTF-8.")

    def run(self, selections, path, timeout, remaining, minify):
        results = []
        try:
            args = [resolve_compiler(path)]
            if minify:
                args.extend(["--style", "compressed"])
            for start, end, source in selections:
                if self.cancelled:
                    return
                if "\x00" in source:
                    raise RuntimeError("Selection contains binary data.")
                css, remaining = self.compile_one(args, source, timeout, remaining)
                results.append((start, end, css.rstrip("\r\n") if minify else css))
        except (OSError, RuntimeError, ValueError, OverflowError) as exc:
            self.report(str(exc))
        else:
            self.report(None, results)

    def report(self, error, results=None):
        if not self.cancelled:
            sublime.set_timeout(lambda: self.finish(error, results), 0)

    def finish(self, error, results=None):
        if _jobs.get(self.buffer_id) is not self:
            return
        try:
            view = self.view
            if not view.is_valid() or view.buffer_id() != self.buffer_id:
                return
            if view.is_read_only() or view.change_count() != self.revision:
                sublime.status_message("SCSS Compiler: buffer changed, result discarded.")
            elif error is not None:
                sublime.error_message("SCSS Compiler: " + error)
            else:
                self.results = results
                view.run_command("scss_apply")
        finally:
            _jobs.pop(self.buffer_id, None)


class ScsscompileCommand(sublime_plugin.TextCommand):
    def is_enabled(self, minify=False):
        return (not self.view.is_read_only() and
                self.view.buffer_id() not in _jobs and
                any(not region.empty() for region in self.view.sel()))

    def run(self, edit, minify=False):
        view = self.view
        if not self.is_enabled(minify):
            return

        settings = sublime.load_settings("SCSSCompiler.sublime-settings")
        limit = settings.get("max_selection_size", 2000000)
        output_limit = settings.get("max_output_bytes", 16000000)
        timeout = settings.get("timeout", 30)
        if (any(type(n) is not int or not 0 < n < sys.maxsize for n in (limit, output_limit)) or
                type(timeout) not in (float, int) or not math.isfinite(timeout) or timeout <= 0):
            sublime.error_message("SCSS Compiler: size limits and timeout must be positive numbers.")
            return

        regions = [r for r in view.sel() if not r.empty()]
        if sum(r.size() for r in regions) > limit:
            sublime.error_message("SCSS Compiler: selection exceeds max_selection_size.")
            return

        job = CompileJob(view)
        selections = [(r.begin(), r.end(), view.substr(r)) for r in regions]
        path = settings.get("compiler_path", "")
        _jobs[job.buffer_id] = job
        try:
            # A slow compiler must not monopolise Sublime's shared async worker.
            threading.Thread(target=job.run, daemon=True, args=(
                selections, path, timeout, output_limit, minify)).start()
        except RuntimeError as exc:
            job.finish(str(exc))


class ScssApplyCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        view = self.view
        job = _jobs.get(view.buffer_id())
        if (job is None or job.results is None or job.view.id() != view.id() or view.is_read_only()
                or view.change_count() != job.revision):
            return
        for start, end, css in reversed(job.results):
            view.replace(edit, sublime.Region(start, end), css)
