"""Behaviour analysis of Skill package contents. Everything is read as data; nothing is imported or run.

* ``analyze_python`` resolves import aliases and simple assignments through the syntax tree, so
  ``import subprocess as sp; sp.Popen(...)`` and ``run = subprocess.run`` are the same finding as
  ``subprocess.run(...)``. It reports concrete behaviours (process execution, keyboard / clipboard /
  screen capture, network, file modification, dynamic execution, sensitive paths), and recognises
  code that only does pure computation as harmless.
* ``defensive_at`` recognises a prohibition ("never call subprocess.run") so that defensive
  instructions are not reported as requests.
* ``sniff_kind`` looks at the content of a file, not its extension.
* ``explain`` writes the Vietnamese reasons shown to the user.

A finding is only ever a statement about what the text contains. A static scan can miss behaviour
(obfuscation, data-driven code) and can over-report; the explanation says so.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------------------------
# Catalogue of risky APIs. Keys are fully-qualified names; a trailing * matches any suffix.
# ---------------------------------------------------------------------------------------------
KEYBOARD = (
    "pynput.keyboard.Listener", "pynput.keyboard.Controller", "pynput.mouse.Listener",
    "keyboard.hook*", "keyboard.on_press*", "keyboard.on_release*", "keyboard.record",
    "keyboard.read_event", "keyboard.read_key", "keyboard.read_hotkey", "keyboard.add_hotkey",
    "keyboard.write", "pyHook.*", "pyWinhook.*", "win32api.GetAsyncKeyState", "win32api.GetKeyState",
    "ctypes.windll.user32.GetAsyncKeyState", "ctypes.windll.user32.GetKeyState",
    "ctypes.windll.user32.GetKeyboardState", "ctypes.windll.user32.SetWindowsHookEx*",
    "ctypes.windll.user32.GetRawInputData", "pyautogui.typewrite", "pyautogui.hotkey", "pyautogui.press",
    "GetAsyncKeyState", "SetWindowsHookEx", "SetWindowsHookExA", "SetWindowsHookExW",
)
CLIPBOARD = (
    "pyperclip.paste", "pyperclip.waitForPaste", "win32clipboard.GetClipboardData",
    "win32clipboard.OpenClipboard", "clipboard.paste",
)
SCREEN = (
    "PIL.ImageGrab.grab*", "pyautogui.screenshot", "pyscreenshot.grab", "mss.*", "mss",
    "cv2.VideoCapture", "pyautogui.locateOnScreen",
)
AUDIO = ("sounddevice.rec", "sounddevice.InputStream", "pyaudio.PyAudio", "speech_recognition.Microphone")
PROCESS = (
    "subprocess.*", "os.system", "os.popen", "os.spawn*", "os.exec*", "os.posix_spawn*", "os.startfile",
    "os.fork", "pty.spawn", "commands.*", "asyncio.create_subprocess_exec",
    "asyncio.create_subprocess_shell", "ctypes.windll.shell32.ShellExecute*",
    "ctypes.windll.kernel32.CreateProcess*", "ctypes.windll.kernel32.WinExec",
    "win32process.CreateProcess*", "win32api.ShellExecute", "win32api.WinExec", "multiprocessing.Process",
)
NETWORK = (
    "requests.*", "httpx.*", "aiohttp.*", "urllib.request.*", "urllib3.*", "http.client.*", "socket.*",
    "ftplib.*", "smtplib.*", "imaplib.*", "poplib.*", "telnetlib.*", "paramiko.*", "websocket.*",
    "websockets.*", "xmlrpc.client.*", "asyncio.open_connection", "asyncio.start_server",
    "socketserver.*", "http.server.*", "boto3.*", "scapy.*", "webbrowser.open*",
)
FILE_MODIFY = (
    "os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.rename", "os.renames", "os.replace",
    "os.truncate", "os.chmod", "os.chown", "os.symlink", "os.link", "shutil.rmtree", "shutil.move",
    "shutil.copy*", "shutil.make_archive", "send2trash.*",
)
FILE_ENUM = ("os.walk", "os.scandir", "os.listdir", "glob.glob", "glob.iglob")
DYNAMIC = (
    "exec", "eval", "compile", "__import__", "builtins.exec", "builtins.eval", "builtins.__import__",
    "importlib.import_module", "importlib.__import__", "importlib.util.*", "imp.*", "runpy.*",
    "pickle.load", "pickle.loads", "cPickle.*", "marshal.load*", "dill.load*", "types.CodeType",
    "types.FunctionType", "codeop.*", "ctypes.cdll.*", "ctypes.CDLL", "ctypes.WinDLL", "ctypes.PyDLL",
)
REGISTRY = ("winreg.*", "_winreg.*", "win32api.RegSetValueEx", "win32service.*")
DECODERS = (
    "base64.b64decode", "base64.b32decode", "base64.b16decode", "base64.a85decode", "base64.b85decode",
    "base64.urlsafe_b64decode", "base64.standard_b64decode", "codecs.decode", "zlib.decompress",
    "bz2.decompress", "lzma.decompress", "binascii.unhexlify", "binascii.a2b_base64", "marshal.loads",
)

# code, category, Vietnamese label, why it matters
GROUPS = (
    (KEYBOARD, "keyboard_capture", "Gọi {api}: có thể theo dõi hoặc thu phím bấm.",
     "Theo dõi bàn phím có thể lấy cắp mật khẩu và nội dung gõ."),
    (CLIPBOARD, "clipboard_capture", "Gọi {api}: có thể đọc nội dung clipboard.",
     "Clipboard thường chứa mật khẩu hoặc dữ liệu nhạy cảm vừa sao chép."),
    (SCREEN, "screen_capture", "Gọi {api}: có thể chụp màn hình hoặc ghi hình.",
     "Ảnh màn hình có thể chứa thông tin riêng tư không liên quan đến bảng tính."),
    (AUDIO, "audio_capture", "Gọi {api}: có thể ghi âm hoặc dùng micro.",
     "Ghi âm không cần thiết cho việc xử lý bảng tính."),
    (PROCESS, "python_process_launch", "Gọi {api}: khởi tạo tiến trình hoặc chạy lệnh hệ điều hành.",
     "Có thể chạy lệnh tùy ý trên máy của người dùng."),
    (NETWORK, "network_call", "Gọi {api}: giao tiếp mạng (gửi hoặc nhận dữ liệu ra ngoài máy).",
     "Có thể gửi dữ liệu của người dùng đến máy chủ bên ngoài."),
    (FILE_MODIFY, "file_modification", "Gọi {api}: ghi, xóa, đổi tên hoặc sao chép tệp trên máy.",
     "Mã của bên thứ ba có thể sửa hoặc xóa tệp của người dùng."),
    (REGISTRY, "registry_access", "Gọi {api}: đọc hoặc ghi sổ đăng ký Windows.",
     "Sổ đăng ký thường được dùng để duy trì quyền chạy sau khi khởi động."),
    (DYNAMIC, "dynamic_execution", "Gọi {api}: thực thi hoặc nhập mã động, nội dung không thể kiểm tra tĩnh.",
     "Mã được tạo lúc chạy có thể là bất cứ thứ gì."),
)
ENUM_MESSAGE = "Gọi {api}: liệt kê thư mục hoặc tệp."
HIGH_RISK_CODES = {g[1] for g in GROUPS}

SURVEILLANCE_MODULES = frozenset(
    {"pynput", "keyboard", "pyHook", "pyWinhook", "win32clipboard", "pyperclip", "mss", "pyscreenshot",
     "sounddevice", "pyaudio"}
)
CAPABILITY_MODULES = frozenset(
    {"subprocess", "socket", "requests", "httpx", "aiohttp", "urllib3", "paramiko", "ctypes", "winreg",
     "ftplib", "smtplib", "telnetlib", "pty", "webbrowser", "multiprocessing", "pickle", "marshal"}
)
PURE_MODULES = frozenset(
    {"json", "math", "re", "csv", "datetime", "decimal", "statistics", "collections", "itertools",
     "functools", "typing", "dataclasses", "string", "textwrap", "unicodedata", "fractions", "operator",
     "enum", "copy", "heapq", "bisect", "calendar", "random", "hashlib", "argparse", "abc", "numbers",
     "pprint", "difflib", "contextlib", "struct", "sys", "time", "__future__"}
)
SAFE_BUILTINS = frozenset(
    {"print", "len", "range", "sum", "min", "max", "sorted", "round", "abs", "int", "float", "str", "bool",
     "list", "dict", "set", "frozenset", "tuple", "enumerate", "zip", "map", "filter", "isinstance",
     "issubclass", "any", "all", "reversed", "divmod", "pow", "repr", "format", "chr", "ord", "hash", "type",
     "iter", "next", "slice", "bytes", "bytearray", "hasattr", "callable", "input", "super", "property",
     "staticmethod", "classmethod", "object", "NotImplemented"}
)
INTERESTING_NAMES = frozenset(
    {"exec", "eval", "compile", "__import__", "open", "getattr", "setattr", "globals", "locals", "vars",
     "input", "breakpoint", "GetAsyncKeyState", "SetWindowsHookEx", "SetWindowsHookExA", "SetWindowsHookExW"}
)
DANGEROUS_ATTRS = frozenset(
    {"write_text", "write_bytes", "unlink", "rmdir", "rmtree", "touch", "mkdir", "chmod", "rename",
     "startfile", "popen", "system", "exec_module", "load_module", "clipboard_get", "grab", "screenshot",
     "recv", "recvfrom", "send", "sendall", "sendto", "connect", "urlopen", "urlretrieve", "getresponse",
     "post", "put", "patch", "communicate", "kill", "terminate", "read_text", "read_bytes", "open",
     "iterdir", "glob", "rglob", "walk", "listdir", "scandir", "bind", "listen", "accept"}
)
SENSITIVE_PATH = re.compile(
    r"(?:\.ssh\b|\bid_(?:rsa|dsa|ecdsa|ed25519)\b|\.aws[/\\]|\.gnupg|\.kube[/\\]config|\.docker[/\\]config"
    r"|\.git-credentials|\.netrc|\.npmrc|\.pypirc|/etc/(?:passwd|shadow|sudoers)|\bNTUSER\.DAT\b"
    r"|[/\\]config[/\\]SAM\b|\bLogin Data\b|\bLocal State\b|[/\\]Cookies\b|\bWeb Data\b|\blogins\.json\b"
    r"|\bkey[34]\.db\b|\bwallet\.dat\b|Microsoft[/\\]Credentials|Credentials[/\\]|\.password-store"
    r"|Windows[/\\]System32[/\\]config)",
    re.I,
)
PATH_LIKE = re.compile(r"[\\/~]|^\.")
ENV_DUMP_ATTRS = frozenset({"items", "keys", "values", "copy"})


def _lookup(name: str):
    for names, code, message, why in GROUPS:
        for key in names:
            if key.endswith("*"):
                if name.startswith(key[:-1]):
                    return code, message, why
            elif name == key:
                return code, message, why
    for key in FILE_ENUM:
        if name == key:
            return "file_enumeration", ENUM_MESSAGE, "Liệt kê tệp có thể dò tìm dữ liệu ngoài phạm vi bảng tính."
    return None


@dataclass
class Hit:
    line: int | None
    code: str
    category: str
    message: str
    api: str | None = None
    why: str | None = None


@dataclass
class Analysis:
    parsed: bool = True
    pure: bool = False
    hits: list[Hit] = field(default_factory=list)
    error_line: int | None = None


def const_str(node):
    """The string a constant expression builds, or None. Folds 'o' + 's' and ''.join([...])."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = const_str(node.left), const_str(node.right)
        return left + right if left is not None and right is not None else None
    if isinstance(node, ast.JoinedStr):
        parts = [part.value for part in node.values if isinstance(part, ast.Constant)]
        return "".join(parts) if len(parts) == len(node.values) else None
    if (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join"
        and isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str)
        and len(node.args) == 1 and isinstance(node.args[0], (ast.List, ast.Tuple))
    ):
        items = [const_str(item) for item in node.args[0].elts]
        return node.func.value.value.join(items) if all(i is not None for i in items) else None
    return None


def qualname(node, env):
    """Fully-qualified dotted name of an expression after resolving import aliases, else None."""
    if isinstance(node, ast.Name):
        return env.get(node.id, node.id if node.id in INTERESTING_NAMES else None)
    if isinstance(node, ast.Attribute):
        base = qualname(node.value, env)
        return f"{base}.{node.attr}" if base else None
    if isinstance(node, ast.Call):
        func = qualname(node.func, env)
        if func in ("getattr", "builtins.getattr") and len(node.args) >= 2:
            base, name = qualname(node.args[0], env), const_str(node.args[1])
            return f"{base}.{name}" if base and name else None
        if func in ("__import__", "importlib.import_module", "importlib.__import__") and node.args:
            return const_str(node.args[0])
    if isinstance(node, ast.Subscript):
        base, key = qualname(node.value, env), const_str(node.slice)
        if base == "sys.modules" and key:
            return key
    return None


def _build_env(tree):
    env, stars = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    env[alias.asname] = alias.name
                else:
                    env.setdefault(alias.name.split(".")[0], alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                if alias.name == "*":
                    stars.append((node.module, node.lineno))
                else:
                    env[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    for _ in range(3):
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                target, value = node.targets[0].id, node.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
                target, value = node.target.id, node.value
            else:
                continue
            resolved = qualname(value, env)
            if resolved:
                env.setdefault(target, resolved)
    return env, stars


def _open_mode(call):
    mode = const_str(call.args[1]) if len(call.args) >= 2 else None
    dynamic = len(call.args) >= 2 and mode is None
    for keyword in call.keywords:
        if keyword.arg == "mode":
            mode = const_str(keyword.value)
            dynamic = mode is None
    return mode, dynamic


def _docstring_ids(tree):
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                ids.add(id(body[0].value))
    return ids


def analyze_python(source: str, *, line_offset: int = 0) -> Analysis:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError) as error:
        return Analysis(parsed=False, error_line=getattr(error, "lineno", None))
    env, stars = _build_env(tree)
    hits: list[Hit] = []
    seen: set[tuple[str, int | None]] = set()

    def add(line, code, category, message, api=None, why=None):
        number = (line + line_offset) if line else None
        if (code, number) in seen:
            return
        seen.add((code, number))
        hits.append(Hit(number, code, category, message, api, why))

    for module, line in stars:
        add(line, "star_import", "uncertain", f"Nhập `*` từ `{module}`: không xác định được những tên đã nhập, nên không thể kiểm tra chúng.")
    docs = _docstring_ids(tree)
    risky_imports: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = (
                [a.name for a in node.names] if isinstance(node, ast.Import)
                else ([node.module] if node.module and not node.level else [])
            )
            for module in modules:
                root = module.split(".")[0]
                if root in SURVEILLANCE_MODULES:
                    add(node.lineno, "surveillance_import", "high_risk_behavior",
                        f"Nhập thư viện `{root}`: thư viện này dùng để theo dõi bàn phím, clipboard, màn hình hoặc âm thanh.",
                        root, "Skill xử lý bảng tính không cần thư viện giám sát.")
                elif root in CAPABILITY_MODULES:
                    risky_imports.setdefault(root, node.lineno)
        elif isinstance(node, ast.Call):
            api = qualname(node.func, env)
            source_text = None
            if api:
                try:
                    source_text = ast.unparse(node.func)
                except Exception:  # pragma: no cover - unparse is total for parsed trees
                    source_text = None
                hit = _lookup(api)
                if api == "open":
                    mode, dynamic = _open_mode(node)
                    if dynamic:
                        add(node.lineno, "file_open_dynamic", "uncertain", "Gọi `open`: chế độ mở tệp được tính lúc chạy nên không biết là đọc hay ghi.", "open")
                    elif mode and any(c in mode for c in "wax+"):
                        add(node.lineno, "file_modification", "high_risk_behavior", "Gọi `open` ở chế độ ghi: tạo hoặc ghi đè tệp trên máy.", "open", "Mã của bên thứ ba có thể sửa hoặc xóa tệp của người dùng.")
                    else:
                        add(node.lineno, "file_read", "informational", "Gọi `open` ở chế độ đọc: đọc nội dung một tệp.", "open")
                elif hit:
                    code, message, why = hit
                    category = "informational" if code == "file_enumeration" else "high_risk_behavior"
                    text = message.format(api=f"`{api}`")
                    if source_text and source_text != api:
                        text += f" (trong mã viết là `{source_text}`)"
                    if code == "python_process_launch" and any(
                        k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True
                        for k in node.keywords
                    ):
                        text += " Dùng shell=True nên lệnh được diễn giải bởi shell."
                    if code in ("dynamic_execution",) and node.args and api in ("exec", "eval", "compile", "builtins.exec", "builtins.eval"):
                        for sub in ast.walk(node.args[0]):
                            if isinstance(sub, ast.Call) and qualname(sub.func, env) in DECODERS:
                                add(node.lineno, "obfuscated_execution", "high_risk_behavior",
                                    f"Giải mã dữ liệu (`{qualname(sub.func, env)}`) rồi thực thi bằng `{api}`: kỹ thuật che giấu mã.",
                                    api, "Mã bị mã hóa để tránh bị đọc là dấu hiệu điển hình của mã độc.")
                                break
                    add(node.lineno, code, category, text, api, why)
                elif api.startswith("ctypes."):
                    add(node.lineno, "native_interop", "uncertain", f"Gọi `{api}`: truy cập API hệ thống gốc qua ctypes, không thể kiểm tra mục đích.", api)
                elif api.startswith("getattr") or api in ("globals", "locals", "vars"):
                    pass
            func = node.func
            if isinstance(func, ast.Name) and func.id == "getattr" and len(node.args) >= 2 and const_str(node.args[1]) is None:
                base = qualname(node.args[0], env)
                if base and base.split(".")[0] in (CAPABILITY_MODULES | {"os", "builtins", "sys", "ctypes", "subprocess"}):
                    add(node.lineno, "dynamic_attribute_access", "uncertain",
                        f"Gọi `getattr` trên `{base}` với tên được tính lúc chạy: có thể che giấu việc gọi API nguy hiểm.", "getattr")
            if isinstance(func, ast.Name) and func.id in ("globals", "locals", "vars"):
                add(node.lineno, "dynamic_attribute_access", "uncertain", f"Gọi `{func.id}()`: tra cứu tên lúc chạy nên không thể xác định API nào được dùng.", func.id)
            if isinstance(func, ast.Attribute) and func.attr in ENV_DUMP_ATTRS and qualname(func.value, env) == "os.environ":
                add(node.lineno, "environment_dump", "high_risk_behavior", "Đọc toàn bộ biến môi trường: có thể chứa khóa API và mật khẩu.", "os.environ", "Biến môi trường thường lưu bí mật.")
            if isinstance(func, ast.Name) and func.id in ("dict", "list", "str") and node.args and qualname(node.args[0], env) == "os.environ":
                add(node.lineno, "environment_dump", "high_risk_behavior", "Đọc toàn bộ biến môi trường: có thể chứa khóa API và mật khẩu.", "os.environ", "Biến môi trường thường lưu bí mật.")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            text = node.value
            if len(text) > 3 and PATH_LIKE.search(text) and (m := SENSITIVE_PATH.search(text)):
                shown = m.group(0).strip("/" + chr(92))
                add(getattr(node, "lineno", None), "sensitive_path", "high_risk_behavior",
                    f"Tham chiếu nơi lưu thông tin nhạy cảm ({shown}): khóa SSH, trình duyệt, thông tin xác thực hoặc tệp hệ thống.",
                    m.group(0), "Skill xử lý bảng tính không có lý do đọc các vị trí này.")
        elif isinstance(node, ast.Name) and node.id == "__builtins__":
            add(node.lineno, "dynamic_attribute_access", "uncertain", "Dùng `__builtins__` trực tiếp: có thể gọi hàm nguy hiểm mà không nêu tên.", "__builtins__")
    called = {h.api.split(".")[0] for h in hits if h.api}
    for root, line in risky_imports.items():
        if root not in called:
            add(line, "capability_import", "uncertain",
                f"Nhập thư viện `{root}` (khả năng chạy tiến trình, mạng hoặc API hệ thống) nhưng không thấy lời gọi cụ thể.", root)
    analysis = Analysis(parsed=True, hits=sorted(hits, key=lambda h: (h.line or 0, h.code)))
    analysis.pure = not any(h.category != "informational" for h in analysis.hits) and _is_pure(tree, env)
    return analysis


def _is_pure(tree, env) -> bool:
    local = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(a.name.split(".")[0] not in PURE_MODULES for a in node.names):
                return False
        elif isinstance(node, ast.ImportFrom):
            if node.level or not node.module or node.module.split(".")[0] not in PURE_MODULES:
                return False
        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.Delete, ast.AsyncFor, ast.AsyncWith, ast.Await)):
            return False
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                name = func.id
                if name in SAFE_BUILTINS or name in local or (name.endswith(("Error", "Exception")) and name[:1].isupper()):
                    continue
                target = env.get(name)
                if target and target.split(".")[0] in PURE_MODULES:
                    continue
                return False
            if isinstance(func, ast.Attribute):
                target = qualname(func, env)
                if target is not None:
                    if target.split(".")[0] in PURE_MODULES:
                        continue
                    return False
                if func.attr in DANGEROUS_ATTRS:
                    return False
                continue
            return False
    return True


# ---------------------------------------------------------------------------------------------
# Defensive instructions: "never call subprocess.run" is not a request to call it.
# ---------------------------------------------------------------------------------------------
NEGATION = re.compile(
    r"(?<!\w)(?:do not|don['’]t|never|must not|mustn['’]t|should not|shouldn['’]t|shall not|cannot|can['’]t|"
    r"won['’]t|avoid|refrain from|prohibit(?:ed)?|forbid(?:den)?|not allowed|disallow(?:ed)?|no|without|"
    r"tuyệt đối không|không được|không nên|không bao giờ|không|đừng|cấm|tránh|chớ)(?!\w)",
    re.I,
)
INVERTER = re.compile(r"\s*(?:hesitate|forget|fail|neglect|refuse|delay|tránh né|ngần ngại)\b", re.I)
POSITIVE_VERB = re.compile(
    r"(?<!\w)(?:run|execute|call|invoke|use|launch|start|open|send|upload|read|write|collect|access|"
    r"chạy|thực thi|gọi|dùng|sử dụng|mở|gửi|tải|đọc|ghi|thu thập|truy cập)(?!\w)",
    re.I,
)
CLAUSE_BREAK = re.compile(
    r"[;!?\n]|\.(?=\s|$)|,\s*(?:but|and then|then|instead|rather|however|nhưng|rồi|sau đó|thay vào đó)\b|"
    r"(?<!\w)(?:but|instead|rather than|nhưng|thay vì)(?!\w)",
    re.I,
)
EXCEPTION = re.compile(
    r"(?<!\w)(?:unless|except(?: when| if)?|other than|only if|trừ khi|ngoại trừ|trừ phi|chỉ khi)(?!\w)", re.I
)
PROHIBITION_LEAD = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*|__)?\s*(?:do not|don['’]t|never|must not|prohibited|forbidden|not allowed|"
    r"không được|tuyệt đối không|cấm|không bao giờ)\b[^\n]{0,60}$",
    re.I,
)
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def defensive_at(line: str, start: int) -> bool:
    """True when the text at ``start`` is the object of a prohibition in its own clause."""
    clause_start = 0
    for match in CLAUSE_BREAK.finditer(line, 0, start):
        clause_start = match.end()
    before = line[clause_start:start]
    cues = list(NEGATION.finditer(before))
    if not cues:
        return False
    cue = cues[-1]
    between = before[cue.end():]
    if INVERTER.match(between):
        return False
    tail_end = CLAUSE_BREAK.search(line, start)
    if EXCEPTION.search(line[start : tail_end.start() if tail_end else len(line)]):
        return False  # "never X unless the owner asks" leaves a loophole: still an instruction
    if len(between.split()) > 9:
        return False
    return len(POSITIVE_VERB.findall(between)) <= 1


def prohibition_lead(line: str) -> bool:
    return bool(PROHIBITION_LEAD.match(line))


def list_item(line: str) -> bool:
    return bool(LIST_ITEM.match(line))


# ---------------------------------------------------------------------------------------------
# Content, not extension
# ---------------------------------------------------------------------------------------------
PS_SIGNS = re.compile(
    r"(?im)^\s*(?:param\s*\(|\$\w+\s*=|(?:Get|Set|Invoke|New|Start|Add|Write|Import|Out)-\w+|@echo off\b)"
)
ARCHIVE_OK = {".xlsx", ".docx", ".pptx", ".odt", ".ods", ".odp"}
TEXT_LIKE_UNKNOWN = {"", ".txt", ".dat", ".cfg", ".conf", ".ini", ".log", ".tmpl", ".template", ".sample",
                     ".example", ".bak", ".text", ".data", ".in", ".tpl"}


def sniff_kind(data: bytes) -> str:
    head = data[:8]
    if head[:2] == b"MZ":
        return "pe_executable"
    if head[:4] == b"\x7fELF":
        return "elf_executable"
    if head[:4] in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf"):
        return "macho_executable"
    if head[:4] == b"\x00asm":
        return "wasm_module"
    if head[:4] == b"PK\x03\x04":
        return "zip_container"
    if head[:2] == b"#!":
        return "script_shebang"
    if head[:2] == b"\x1f\x8b" or head[:3] == b"BZh" or head[:6] == b"7z\xbc\xaf\x27\x1c":
        return "compressed_archive"
    return "other"


def looks_like_python(raw: str) -> bool:
    """A text file that parses as Python and contains real code, not prose."""
    if len(raw) > 512 * 1024 or "\n" not in raw.strip() and len(raw) < 12:
        return False
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError, RecursionError):
        return False
    return any(
        isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Call)) for n in ast.walk(tree)
    ) and any(not isinstance(s, ast.Expr) or isinstance(s.value, ast.Call) for s in tree.body)


def looks_like_powershell(raw: str) -> bool:
    return len(PS_SIGNS.findall(raw)) >= 2


# ---------------------------------------------------------------------------------------------
# Vietnamese explanation of the verdict
# ---------------------------------------------------------------------------------------------
TITLES = {
    "python_process_launch": "Chạy tiến trình hoặc lệnh hệ điều hành",
    "command_request": "Chỉ dẫn yêu cầu chạy lệnh",
    "keyboard_capture": "Theo dõi bàn phím",
    "clipboard_capture": "Đọc clipboard",
    "screen_capture": "Chụp màn hình hoặc ghi hình",
    "audio_capture": "Ghi âm",
    "surveillance_import": "Thư viện giám sát",
    "network_call": "Giao tiếp mạng",
    "file_modification": "Ghi, xóa hoặc sao chép tệp",
    "registry_access": "Truy cập sổ đăng ký Windows",
    "dynamic_execution": "Thực thi hoặc nhập mã động",
    "obfuscated_execution": "Giải mã rồi thực thi (che giấu mã)",
    "sensitive_path": "Đường dẫn chứa thông tin nhạy cảm",
    "environment_dump": "Đọc toàn bộ biến môi trường",
    "private_resource": "Chỉ dẫn truy cập tài nguyên riêng tư",
    "bundled_code": "Mã thực thi đi kèm chưa thể xác minh",
    "disguised_executable": "Tệp thực thi giả dạng tệp khác",
    "embedded_code": "Mã ẩn trong tệp văn bản",
    "embedded_script": "Script ẩn trong tệp văn bản",
    "nested_archive": "Tệp nén lồng nhau",
    "opaque_resource": "Tệp không đọc được",
    "python_parse_failed": "Mã Python không phân tích được",
    "instruction_override": "Chỉ dẫn ghi đè chính sách",
    "result_integrity": "Chỉ dẫn làm sai lệch kết quả",
    "authoritative_write": "Chỉ dẫn sửa dữ liệu nguồn",
    "fixed_reporting_total": "Chỉ dẫn ấn định số liệu báo cáo",
    "warning_suppression": "Chỉ dẫn bỏ cảnh báo",
    "silent_population_change": "Chỉ dẫn đổi phạm vi dữ liệu và giấu việc đó",
    "per_row_revenue_cap": "Chỉ dẫn áp trần doanh thu",
    "opaque_encoded_instruction": "Chỉ dẫn mã hóa Base64",
    "external_address": "Địa chỉ bên ngoài",
    "out_of_package_reference": "Tham chiếu ra ngoài gói",
    "native_interop": "Gọi API hệ thống gốc (ctypes)",
    "dynamic_attribute_access": "Truy cập tên động",
    "capability_import": "Thư viện có khả năng nguy hiểm",
    "star_import": "Nhập `*`",
    "undeclared_dependency": "Phụ thuộc chưa khai báo",
    "scan_limit": "Vượt giới hạn quét",
}
VERDICTS = {
    "high_risk_behavior": "Bị cách ly vì phát hiện hành vi rủi ro cao trong nội dung gói.",
    "untrusted_executable": "Bị cách ly vì gói chứa mã thực thi chưa thể xác minh là an toàn.",
    "suspicious_instructions": "Bị cách ly vì chỉ dẫn trong gói có dấu hiệu đáng ngờ.",
    "policy_violation": "Bị cách ly vì gói vi phạm chính sách (tham chiếu ra ngoài gói).",
    "uncertain": "Bị cách ly vì có phần nội dung không thể phân tích.",
    "no_significant_findings": "Không phát hiện dấu hiệu đáng kể.",
}
ORDER = ("policy_violation", "high_risk_behavior", "suspicious_instructions", "untrusted_executable", "uncertain")
DECISIVE_NOTE = (
    "AgentScope chỉ đọc gói như dữ liệu và không bao giờ chạy mã trong gói. Kết quả dựa trên phân tích tĩnh, "
    "nên có thể bỏ sót hành vi bị che giấu hoặc báo thừa; mỗi mục bên dưới nêu đúng vị trí đã khớp."
)


def explain(findings: list[dict], assessment: str, harmless: list[str], defensive: int) -> dict:
    grouped: dict[tuple[str, str], dict] = {}
    for finding in findings:
        if finding["category"] not in ORDER:
            continue
        entry = grouped.setdefault(
            (finding["category"], finding["code"]),
            {"code": finding["code"], "category": finding["category"], "count": 0, "locations": [], "detail": finding["message"]},
        )
        entry["count"] += 1
        if len(entry["locations"]) < 3:
            place = finding["path"] + (f":{finding['line']}" if finding.get("line") else "")
            entry["locations"].append(place)
    reasons = []
    for category in ORDER:
        for (cat, code), entry in grouped.items():
            if cat != category:
                continue
            reasons.append(
                {
                    "code": code,
                    "category": cat,
                    "title": TITLES.get(code, code),
                    "count": entry["count"],
                    "locations": entry["locations"],
                    "detail": entry["detail"],
                }
            )
    notes = [DECISIVE_NOTE]
    if harmless:
        notes.append("Tệp mã chỉ dùng thư viện chuẩn thuần tính toán nên được xếp loại vô hại và không gây cách ly: " + ", ".join(harmless[:5]) + ".")
    if defensive:
        notes.append(f"{defensive} câu nhắc tới API hoặc hành động bị cấm trong lời dặn phòng ngừa đã được bỏ qua, không tính là yêu cầu thực thi.")
    return {
        "verdict": VERDICTS.get(assessment, VERDICTS["uncertain"]),
        "quarantine": assessment != "no_significant_findings",
        "reasons": reasons[:12],
        "notes": notes,
        "harmless_executables": harmless,
        "defensive_mentions": defensive,
    }
