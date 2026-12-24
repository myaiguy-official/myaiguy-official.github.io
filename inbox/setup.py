"""MyAIGuy Inbox setup for a private Linux or Windows MCP runtime. Python 3.13."""
import argparse
import getpass
import hashlib
import hmac
import socket
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import warnings
from zipfile import ZipFile

ROOT_URL = "https://myaiguy.com/inbox/"
KIT_HASHES = {'myaiguy-inbox-mcp.zip': '86a2873d167e63583705f1ce3ce8b97aa5e4726412359161d69285cc436028cf', 'myaiguy-inbox-cloud.zip': 'f758283b51cec16a17741b3f46ce57c4be8838a65da8674cec60363882fa5318'}
# These pins apply only to installed copies. New downloads must match the current manifest.
PREVIOUS_INSTALLS = {
    "myaiguy-inbox-cloud.zip": "bee165b3b40ac8420289111a7831de500d50c7e5c7d07063f5c8561916948779",
    "myaiguy-inbox-mcp.zip": "9bc16221f15bc4c514c1fe8fa6a958c6332223b11e23d385259f9159c74200a6",
}
CLIENT_SHA = "a6151511600efad2229d466fad6b5efecbb4df96ceaba997101543d3ec7fb089"
LOCAL_HELP = ("Ask the user to run encryption on their own Windows or Linux machine with Python 3.13 "
              "and a trusted stdio MCP client. Use setup.py install --target local on that machine. "
              "Keep it on for sending. Never ask for computer access, keys or a paid service.")


class SetupError(Exception):
    pass


def setup_require(condition, reason="Check the private installation and disk permissions. No files were reset."):
    if not condition:
        raise SetupError(reason)


def setup_check_path(path, *, private=False, directory=True):
    setup_require(path.is_absolute() and ".." not in path.parts and path.resolve(strict=True) == path)
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        leaf = item == path
        expected = stat.S_ISREG if leaf and not directory else stat.S_ISDIR
        setup_require(expected(info.st_mode) and not getattr(info, "st_file_attributes", 0)
                      & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        if leaf and not directory:
            setup_require(info.st_nlink == 1)
        if sys.platform == "linux":
            sticky = not leaf and info.st_uid == 0 and info.st_mode & stat.S_ISVTX
            setup_require(info.st_uid in (0, os.getuid()) and (not info.st_mode & 0o022 or sticky))
            if leaf:
                setup_require(info.st_uid == os.getuid() and (not private or not info.st_mode & 0o077))


def setup_machine(instance):
    setup_require(sys.version_info[:2] == (3, 13) and sys.flags.isolated and sys.dont_write_bytecode,
                  "Use Python 3.13 with -I -B. " + LOCAL_HELP)
    setup_require(re.fullmatch("[a-z][a-z0-9_-]{0,23}", instance), "Choose a simple lowercase instance name.")
    setup_require(not os.getenv("SSLKEYLOGFILE"), "Disable TLS key logging before setup.")
    install_home = os.getenv("MYAIGUY_INSTALL_HOME") if sys.platform == "linux" else None
    if sys.platform == "linux":
        setup_require(0 != os.getuid() == os.geteuid() and os.getgid() == os.getegid(),
                      "Use a dedicated non-root Linux account. " + LOCAL_HELP)
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        home = Path.home() if install_home is None else Path(install_home)
        kit = "myaiguy-inbox-cloud.zip"
    elif sys.platform == "win32":
        home, kit = Path(os.environ["LOCALAPPDATA"]), "myaiguy-inbox-mcp.zip"
        setup_require(re.fullmatch("[A-Za-z]:", home.drive), LOCAL_HELP)
    else:
        raise SetupError(LOCAL_HELP)
    if install_home is None:
        setup_check_path(home)
    else:
        # An invalid persistent volume must never silently fall back to ephemeral HOME.
        try:
            setup_require(home.anchor == "/" and home.name and str(home) == install_home.rstrip("/"))
            setup_check_path(home, private=True)
            setup_require(stat.S_IMODE(home.lstat().st_mode) == 0o700)
        except (OSError, ValueError, SetupError):
            raise SetupError("MYAIGUY_INSTALL_HOME must be an existing absolute directory owned by "
                             "this account, with mode 0700, safe parents and no symlinks.") from None
    return home / ("MyAIGuyInboxLink-" + instance), kit


def setup_download(kit):
    problem = "The official sender download could not be verified. Stop and get the current setup.py."
    setup_require(kit in KIT_HASHES, problem)
    try:
        conn = inbox_https("myaiguy.com", timeout=35)
        try:
            conn.request("GET", "/inbox/" + kit, headers={"User-Agent": "MyAIGuy-Inbox-Setup/1"})
            reply = conn.getresponse()
            setup_require(reply.status == 200, f"Sender download failed (HTTP {reply.status}). No redirects allowed.")
            data = reply.read(512001)
        finally:
            conn.close()
        setup_require(len(data) <= 512000 and hmac.compare_digest(
            hashlib.sha256(data).hexdigest(), KIT_HASHES[kit]), problem)
        return data
    except SetupError:
        raise
    except ProxyConfigurationError:
        raise SetupError("Check the host proxy settings and HTTPS proxy support in Python.") from None
    except socket.gaierror:
        raise SetupError("Sender download failed during name resolution. Check the runtime proxy and DNS.") from None
    except ssl.SSLError:
        raise SetupError("Sender download failed TLS verification or negotiation. Check the trusted CA configuration.") from None
    except OSError:
        raise SetupError("Cannot reach the sender download. Check proxy access and verified HTTPS.") from None
    except Exception:
        raise SetupError(problem) from None


def setup_python(root):
    return root / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def setup_run(cmd, message):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PIP_", "PYTHON"))}
    env["PIP_CONFIG_FILE"] = os.devnull
    result = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=360)
    setup_require(result.returncode == 0, message)


def setup_files(root, kit):
    # Revalidate the installed sender against the original pinned archive before pairing.
    path = root / "sender.zip"
    setup_check_path(path, private=True, directory=False)
    setup_require(path.stat().st_size <= 512000)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    current = hmac.compare_digest(digest, KIT_HASHES[kit])
    setup_require(current or ((root / "installed").is_file()
                              and hmac.compare_digest(digest, PREVIOUS_INSTALLS.get(kit, ""))))
    with ZipFile(BytesIO(data)) as bundle:
        expected = {n for n in bundle.namelist() if n.startswith("sender/")}
        setup_require({str(p.relative_to(root)).replace("\\", "/") for p in (root / "sender").iterdir()}
                      == expected)
        for name in expected:
            file = root / name
            setup_check_path(file, private=True, directory=False)
            setup_require(file.stat().st_size == bundle.getinfo(name).file_size
                          and file.read_bytes() == bundle.read(name))
    return current


def setup_install(root, kit, target, persistent):
    if target == "cloud":
        setup_require(sys.platform == "linux" and persistent,
                      "Cloud mode requires Linux and confirmed private persistent storage. " + LOCAL_HELP)
    if os.path.lexists(root):
        setup_check_path(root, private=True)
        mode = root / "installed"
        setup_require(mode.is_file() and mode.read_text() == target,
                      "Existing installation preserved. Use a fresh --instance name for a different setup.")
        setup_require(setup_files(root, kit), "Preserved a previous sender. Use a new --instance for proxy support.")
        return
    setup_require(shutil.disk_usage(root.parent).free >= 256 * 1024 * 1024,
                  "Allow 256 MiB of free disk space for installation. " + LOCAL_HELP)
    data = setup_download(kit)
    root.mkdir(mode=0o700)
    setup_check_path(root, private=True)
    (root / "sender.zip").write_bytes(data)
    with ZipFile(BytesIO(data)) as bundle:
        (root / "sender").mkdir(mode=0o700)
        for name in bundle.namelist():
            if name.startswith("sender/"):
                setup_require(re.fullmatch(r"sender/[a-z0-9_.-]+", name) and ".." not in name)
                with (root / name).open("xb") as target_file:
                    target_file.write(bundle.read(name))
    setup_files(root, kit)
    setup_run([sys.executable, "-I", "-B", "-m", "venv", "--copies", str(root / "venv")],
              "Enable Python 3.13 venv and pip, then install under a new --instance. " + LOCAL_HELP)
    pip = [str(setup_python(root)), "-I", "-B", "-m", "pip", "--isolated", "--disable-pip-version-check"]
    setup_run(pip + ["install", "--only-binary=:all:", "--no-deps", "--no-input", "--no-compile",
                     "--index-url", "https://pypi.org/simple", "-r", str(root / "sender/requirements.txt")],
              "Could not install the pinned packages. Check network and Python support. " + LOCAL_HELP)
    setup_run(pip + ["check"], "Package check failed. Use a fresh --instance. " + LOCAL_HELP)
    # Only a verified virtual environment may initialize the private configuration.
    setup_run([str(setup_python(root)), "-I", "-B", str(Path(__file__).resolve()), "_prepare",
               "--instance", root.name.removeprefix("MyAIGuyInboxLink-")],
              "The protected sender store could not be initialized. " + LOCAL_HELP)
    with (root / "installed").open("x") as marker:
        marker.write(target)


def setup_environment(root, create):
    import assistant
    folder = root / "private"
    env = {"MYAIGUY_PUBLIC_CLIENT": str(folder / "public-client.json")}
    if sys.platform == "linux":
        import host
        state, key = root / "state", folder / "master.key"
        if create:
            folder.mkdir(mode=0o700)
            state.mkdir(mode=0o700)
            with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400), "wb") as f:
                f.write(secrets.token_bytes(32))
                f.flush()
                os.fsync(f.fileno())
        setup_check_path(folder, private=True)
        env.update(MYAIGUY_STATE_DIR=str(state), MYAIGUY_KEY_FILE=str(key))
        os.environ.update(env)
        setup_require(create or (state / "host.vault").is_file())
        host.verify()
    else:
        setup_require(create or folder.is_dir())
        assistant._folder(folder)
        os.environ.update(env)
    return folder, env


def setup_input():
    message = "Supply the complete private phone link through hidden input or confidential stdin."
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        if sys.stdin.isatty():
            link = getpass.getpass("Private setup link (hidden): ")
        else:
            link = sys.stdin.buffer.readline(4097).decode("ascii").rstrip("\r\n")
    setup_require(0 < len(link) <= 4096, message)
    return link


def encrypted_input():
    """Read only a phone-encrypted response. Never treat a raw invitation as a fallback."""
    problem = "Use the MAIE1 encrypted reply from the phone. Do not enter a private link here."
    if sys.stdin.isatty():
        print(problem, file=sys.stderr, flush=True)
    line = sys.stdin.buffer.readline(8195)
    reply = line.removesuffix(b"\n").removesuffix(b"\r")
    setup_require(300 <= len(reply) <= 8192 and re.fullmatch(
        rb"MAIE1\.[A-Za-z0-9_-]+\.\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", reply), problem)
    return reply.decode("ascii")


def setup_main():
    os.umask(0o077)
    logging.disable(logging.CRITICAL)
    # Accept only known actions. Do not echo unrecognized arguments or input.
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.error = lambda *_: (_ for _ in ()).throw(SetupError("Check the command. Never put links in arguments."))
    parser.add_argument("action", choices=["check", "check-download", "install", "request", "pair-encrypted",
                                           "pair", "finish", "_prepare"])
    parser.add_argument("--instance", default="main")
    parser.add_argument("--target", choices=["cloud", "local"])
    parser.add_argument("--persistent", action="store_true")
    args = parser.parse_args()
    root, kit = setup_machine(args.instance)
    if args.action == "check-download":
        data = setup_download(kit)
        print(json.dumps({"kit": kit, "verified": True, "bytes": len(data),
                          "route": inbox_route("myaiguy.com")}))
        return 0
    if args.action == "check":
        import importlib.util
        available = all(importlib.util.find_spec(m) for m in ("venv", "ensurepip", "ssl"))
        setup_require(available and os.access(root.parent, os.W_OK), LOCAL_HELP)
        print(json.dumps({"platform": sys.platform, "python": "3.13",
                          "kit": kit, "downloadRoute": inbox_route("myaiguy.com"),
                          "authRoute": inbox_route("identitytoolkit.googleapis.com"),
                          "cloudCandidate": sys.platform == "linux", "localCandidate": True,
                          "installHome": "MYAIGUY_INSTALL_HOME" if sys.platform == "linux" and
                                         "MYAIGUY_INSTALL_HOME" in os.environ else "default",
                          "existingDirectory": os.path.lexists(root),
                          "pairing": {"loggedInput": ["request", "pair-encrypted"], "privateInput": ["pair"]},
                          "confirm": ["trusted private account", "durable installation directory", "MCP stdio",
                                      "outbound HTTPS", "cloud schedule", "no new charges"],
                          "fallback": LOCAL_HELP}))
        return 0
    if args.action == "install":
        setup_require(args.target is not None, "Choose --target cloud --persistent or --target local.")
        setup_install(root, kit, args.target, args.persistent)
        print("Installation ready. Keep existing entries. Run request for an encrypted phone reply. "
              "Only use pair if private input is available.")
        return 0
    setup_check_path(root, private=True)
    setup_files(root, kit)
    prepare = args.action == "_prepare"
    setup_require(prepare != os.path.lexists(root / "installed"))
    python = setup_python(root)
    setup_check_path(python, directory=False)
    if Path(sys.prefix) != root / "venv":
        return subprocess.call([str(python), "-I", "-B", str(Path(__file__).resolve()),
                                args.action, "--instance", args.instance])
    sys.path.insert(0, str(root / "sender"))
    folder, env = setup_environment(root, prepare)
    if prepare:
        from inbox_mcp import Inbox
        from mcp_server import make_server
        make_server(Inbox())
    elif args.action == "request":
        print(setup_request(folder), flush=True)
        print("Copy the public request above. On Android 0.12.5 or later, tap Connect an assistant "
              "> Copy encrypted reply. Supply only that MAIE1 reply to pair-encrypted.")
    elif args.action in ("pair", "pair-encrypted"):
        if args.action == "pair-encrypted":
            code = pair_encrypted(folder, encrypted_input(), CLIENT_SHA)
        else:
            code = pair_sender(folder, setup_input(), CLIENT_SHA)
        print("Compare all three groups on the phone:", code, flush=True)
        print("If they match, tap Approve assistant. Run finish now to wait for approval.")
    else:
        setup_require(finish_sender(folder), "Approval not confirmed. Keep the current connection.")
        profile = sender_profile(folder)
        config = {"command": str(python), "args": ["-I", "-B", str(root / "sender/inbox_mcp.py"),
                  "--profile", profile], "env": env}
        print(json.dumps({"mcpServers": {"myaiguy-inbox-" + profile: config}}, indent=2))
    return 0


"""Verified HTTPS, optionally through the host's CONNECT proxy. No redirects or direct fallback."""
import base64
from http.client import HTTPSConnection
import os
import re
import ssl
from urllib.parse import unquote_to_bytes, urlsplit
from urllib.request import getproxies_environment, proxy_bypass_environment


class ProxyConfigurationError(ValueError):
    """Safe to classify without printing proxy URLs or credentials."""


def _inbox_proxy(host):
    env = getproxies_environment()
    value = env.get("https") or env.get("all")
    if not value or proxy_bypass_environment(host + ":443", env):
        return None
    try:
        if (len(value) > 8192 or re.search(r"[\x00-\x20\x7f\\?#]", value)
                or re.search(r"%(?![0-9a-fA-F]{2})", value)):
            raise ValueError()
        address = urlsplit(value if "://" in value else "http://" + value)
        if (address.scheme not in ("http", "https") or not address.hostname
                or address.path not in ("", "/") or address.port == 0
                or "%" in address.hostname or address.netloc.endswith(":")
                or address.netloc.count("@") > 1):
            raise ValueError()
        headers = {}
        if address.username is not None:
            user = unquote_to_bytes(address.username)
            password = unquote_to_bytes(address.password or "")
            if b":" in user or not (user or password):
                raise ValueError()
            auth = base64.b64encode(user + b":" + password).decode("ascii")
            headers["Proxy-Authorization"] = "Basic " + auth
        port = address.port or (443 if address.scheme == "https" else 80)
        return address.scheme, address.hostname, port, headers
    except (ValueError, UnicodeError):
        raise ProxyConfigurationError("Check HTTPS_PROXY, ALL_PROXY and NO_PROXY.") from None


def inbox_route(host):
    proxy = _inbox_proxy(host)
    return proxy[0] + "-connect" if proxy else "direct"


def _inbox_tls():
    if os.getenv("SSLKEYLOGFILE"):
        raise ProxyConfigurationError("Disable TLS key logging.")
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def _inbox_urllib3():
    # The installed sender pins urllib3. Before installation, Python 3.13 may only
    # have pip or its bundled wheel. Never fetch a library to initialize the proxy.
    try:
        import urllib3
        return urllib3
    except ModuleNotFoundError as problem:
        if problem.name != "urllib3":
            raise
    try:
        from pip._vendor import urllib3
        return urllib3
    except ModuleNotFoundError as problem:
        if problem.name != "pip":
            raise
    import ensurepip
    import sys
    if not sys.flags.isolated:
        raise ImportError()
    with ensurepip._get_pip_whl_path_ctx() as wheel:
        sys.path.insert(0, str(wheel))
        try:
            from pip._vendor import urllib3
            return urllib3
        finally:
            sys.path.pop(0)


class _TLSProxyTunnel:
    """Use a verified outer TLS connection as well as TLS to the destination."""

    def __init__(self, host, timeout, proxy):
        try:
            urllib3 = _inbox_urllib3()
        except (ImportError, AttributeError, OSError):
            raise ProxyConfigurationError("An HTTPS proxy needs urllib3 or a Python with pip.") from None
        _, name, port, auth = proxy
        authority = f"[{name}]" if ":" in name else name
        self._url = "https://" + host
        self._response = None
        self._pool = urllib3.ProxyManager(
            f"https://{authority}:{port}", proxy_headers=auth, proxy_ssl_context=_inbox_tls(),
            ssl_context=_inbox_tls(), cert_reqs=ssl.CERT_REQUIRED, use_forwarding_for_https=False,
            timeout=timeout, retries=False)

    def request(self, method, path, body=None, headers=None):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected a relative HTTPS request path.")
        try:
            self._response = self._pool.request(
                method, self._url + path, body=body, headers={"Accept-Encoding": "identity", **(headers or {})},
                preload_content=False, decode_content=False, redirect=False, retries=False)
            self.status = self._response.status
        except Exception:
            raise OSError("Verified HTTPS tunnel failed.") from None

    def getresponse(self):
        return self

    def getheader(self, name, default=None):
        return self._response.headers.get(name, default)

    def read(self, limit):
        try:
            return self._response.read(limit, decode_content=False)
        except Exception:
            raise OSError("Could not read the HTTPS response.") from None

    def close(self):
        if self._response is not None:
            self._response.close()
        self._pool.clear()


def inbox_https(host, timeout):
    """The caller selects the fixed service host. Only the proxy resolves tunneled destinations."""
    proxy = _inbox_proxy(host)
    if proxy and proxy[0] == "https":
        return _TLSProxyTunnel(host, timeout, proxy)
    if proxy:
        _, name, port, auth = proxy
        conn = HTTPSConnection(name, port, timeout=timeout, context=_inbox_tls())
        conn.set_tunnel(host, 443, headers=auth)
    else:
        conn = HTTPSConnection(host, timeout=timeout, context=_inbox_tls())
    conn.set_debuglevel(0)
    return conn


# Private setup operations. The verified kit retains the invitation, keys and grants.
import base64
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import time


_LINK_PREFIX = "https://myaiguy.com/inbox/connect.html#v1."
_LINK_ERROR = "Could not confirm this setup. Check the private connection and invitation."
_LINK_WINDOW = 600
_LINK_SKEW = 60


@contextmanager
def _link_safe():
    try:
        yield
    except Exception:
        raise RuntimeError(_LINK_ERROR) from None


def _link_check(valid):
    if not valid:
        raise RuntimeError(_LINK_ERROR)


def _link_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")


def _link_unique(pairs):
    obj = dict(pairs)
    _link_check(len(obj) == len(pairs))
    return obj


def _link_decode(encoded):
    _link_check(re.fullmatch(r"[A-Za-z0-9_-]+", encoded))
    raw = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
    _link_check(base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii") == encoded)
    return raw


def _link_client(client, pin):
    _link_check(isinstance(client, dict) and set(client) == {"project", "api", "formats"}
                and re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", client["project"])
                and re.fullmatch(r"[A-Za-z0-9_-]{8,128}", client["api"]))
    formats = client["formats"]
    _link_check(isinstance(formats, dict) and set(formats) == {"messageType", "storageContext"}
                and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", formats["messageType"])
                and re.fullmatch(r"[\x20-\x7e]{1,127}/", formats["storageContext"]))
    _link_check(hmac.compare_digest(hashlib.sha256(_link_json(client)).hexdigest(), pin))


def _link_parse(link, client_sha):
    with _link_safe():
        _link_check(isinstance(link, str) and len(link) <= 4096 and link.startswith(_LINK_PREFIX))
        raw = _link_decode(link[len(_LINK_PREFIX):])
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_link_unique)
        _link_check(isinstance(data, dict) and set(data) == {"invite", "expires", "client"})
        _link_check(len(_link_decode(data["invite"])) == 32)
        expires = data["expires"]
        _link_check(type(expires) is int and 0 < expires - time.time() <= _LINK_WINDOW + _LINK_SKEW)
        _link_client(data["client"], client_sha)
        return data


def _link_read(path):
    info = path.lstat()
    _link_check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 2048)
    if os.name == "nt":
        import storage
        storage._plain(path)
        storage._private(path)
    else:
        _link_check(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) in (0o400, 0o600))
    with path.open("rb") as stream:
        _link_check(os.path.samestat(info, os.fstat(stream.fileno())))
        raw = stream.read(2049)
    _link_check(len(raw) == info.st_size)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_link_unique)


def _link_save(path, value, *, replace=False):
    # The parent is an operator-only directory. Publish completed files without clobbering
    # pre-existing registration data or another setup's initial reservation.
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".pending-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_link_json(value))
            stream.flush()
            os.fsync(fd)
        if replace:
            os.replace(temp, path)
        elif os.name == "nt":
            os.rename(temp, path)
        else:
            os.link(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)
    if os.name != "nt":
        directory = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def binding_exists(folder: Path) -> bool:
    return os.path.lexists(folder / "pairing.json")


def _link_binding(folder):
    item = _link_read(folder / "pairing.json")
    _link_check(isinstance(item, dict) and set(item) == {"profile", "digest", "expires", "client", "verified"}
                and re.fullmatch(r"link-main-[a-f0-9]{22}", item["profile"])
                and all(re.fullmatch(r"[a-f0-9]{64}", item[field]) for field in ("digest", "client"))
                and type(item["expires"]) is int and type(item["verified"]) is bool)
    return item


def sender_profile(folder: Path) -> str:
    with _link_safe():
        return _link_binding(folder)["profile"]


def _link_config(folder, pin, client=None):
    path = folder / "public-client.json"
    _link_check(path.is_absolute() and Path(os.environ["MYAIGUY_PUBLIC_CLIENT"]) == path)
    if client is not None and not os.path.lexists(path):
        _link_save(path, client)
    saved = _link_read(path)
    _link_client(saved, pin)
    import assistant
    import registration
    _link_check(registration.settings() == saved)
    return assistant.configuration()


def _link_connection(root, item):
    import storage
    profile = item["profile"]
    folder = root / ("mcp-" + profile)
    storage._plain(folder, True)
    storage._private(folder)
    suffix = ".dpapi" if os.name == "nt" else ".vault"
    state = storage._read(folder / ("connection" + suffix), "mcp/connection/v1/" + profile)
    _link_check(isinstance(state, dict) and set(state) == {"invite", "verified"}
                and type(state["verified"]) is bool and len(_link_decode(state["invite"])) == 32
                and hmac.compare_digest(hashlib.sha256(state["invite"].encode("ascii")).hexdigest(),
                                        item["digest"]))
    return folder, state


def _link_check_previous(config, previous, same=False):
    """Never supersede a verified connection, including a partially committed grant."""
    import assistant
    import cloud
    root, origin, api = config
    _link_check(not previous["verified"] and (same or previous["expires"] <= time.time()))
    if os.path.lexists(root / ("mcp-" + previous["profile"])):
        old, state = _link_connection(root, previous)
        _link_check(not state["verified"])
        if not same:
            base = assistant._base(old, origin, api, state["invite"])
            suffix = ".dpapi" if os.name == "nt" else ".vault"
            identity = old / "cloud-senders" / ("source-" + base[-1]) / ("identity" + suffix)
            if os.path.lexists(identity):
                with cloud._session(*base) as (_, record, _):
                    _link_check("token" not in record and not record.get("assistant_bound"))


def _link_reserve(folder, config, data, pin):
    root = config[0]
    digest = hashlib.sha256(data["invite"].encode("ascii")).hexdigest()
    previous = _link_binding(folder) if binding_exists(folder) else None
    if previous:
        _link_check(previous["client"] == pin)
        same = hmac.compare_digest(previous["digest"], digest)
        _link_check(not same or previous["expires"] == data["expires"])
        _link_check_previous(config, previous, same)
        if same:
            return previous["profile"]
    # Never attach a setup link to a pre-existing operator or assistant profile.
    profile = "link-main-" + secrets.token_hex(11)
    _link_check(not os.path.lexists(root / ("mcp-" + profile))
                and not os.path.lexists(root.parent / "MyAIGuyInboxLimits" / ("profile-" + profile)))
    binding = dict(profile=profile, digest=digest, expires=data["expires"], client=pin, verified=False)
    _link_save(folder / "pairing.json", binding, replace=previous is not None)
    return profile


class _LinkDeadline:
    """Bound both polling and the kit's own HTTP retry waits by the invitation lifetime."""

    def __init__(self, expires):
        self.expires = expires
        remaining = expires - time.time()
        _link_check(0 < remaining <= _LINK_WINDOW + _LINK_SKEW)
        self.stop = time.monotonic() + min(_LINK_WINDOW, remaining)

    def remaining(self):
        return min(self.expires - time.time(), self.stop - time.monotonic())

    def is_set(self):
        return self.remaining() <= 0

    def wait(self, seconds):
        time.sleep(max(0, min(seconds, self.remaining())))
        return self.is_set()


@contextmanager
def _link_deadline(expires):
    import cloud
    deadline = _LinkDeadline(expires)
    token = cloud.cancel_event.set(deadline)
    try:
        yield deadline
    finally:
        cloud.cancel_event.reset(token)


def pair_sender(folder: Path, link: str, client_sha: str) -> str:
    with _link_safe():
        data = _link_parse(link, client_sha)
        config = _link_config(folder, client_sha, data["client"])
        import assistant
        import inbox_mcp
        import storage
        assistant._folder(config[0])
        with storage._locked(config[0]), _link_deadline(data["expires"]):
            profile = _link_reserve(folder, config, data, client_sha)
            result = inbox_mcp.Inbox(profile).call("connect_assistant", {"invitation": "MAI1." + data["invite"]})
            code = result["comparison"]
            _link_check(re.fullmatch(r"[0-9A-F]{4}( [0-9A-F]{4}){2}", code) and time.time() < data["expires"])
            return code


@contextmanager
def _request_store(folder):
    """One protected record per installation, usable before client registration exists."""
    import storage
    _link_check(folder.is_absolute() and folder.name == "private"
                and Path(os.environ["MYAIGUY_PUBLIC_CLIENT"]) == folder / "public-client.json")
    purpose = "myaiguy/invitation/v1/" + hashlib.sha256(os.fsencode(folder)).hexdigest()
    if os.name == "nt":
        # The kit's normal DPAPI entropy includes metadata supplied by the invitation.
        # Use independent current-user DPAPI entropy for this pre-registration key.
        import win32crypt
        storage._plain(folder, True)
        storage._private(folder)
        lock = folder
        path = folder / "request.dpapi"
        entropy = purpose.encode("ascii")

        def load():
            encrypted = _link_decode(_link_read(path)["protected"])
            _, raw = win32crypt.CryptUnprotectData(encrypted, entropy, None, None, 1)
            return json.loads(raw.decode("ascii"), object_pairs_hook=_link_unique)

        def save(value):
            encrypted = win32crypt.CryptProtectData(_link_json(value), None, entropy, None, None, 1)
            encoded = base64.urlsafe_b64encode(encrypted).rstrip(b"=").decode("ascii")
            _link_save(path, {"protected": encoded}, replace=True)
    else:
        # host.verify() locks the state root during pairing. Use a distinct lock here.
        base = storage.base()
        _link_check(base == folder.parent / "state"
                    and Path(os.environ["MYAIGUY_KEY_FILE"]) == folder / "master.key")
        lock = storage.ensure_folder(base / "requests")
        path = lock / "request.vault"

        def load():
            return storage._read(path, purpose)

        def save(value):
            storage._write(path, value, purpose)

    with storage._locked(lock):
        record = None
        if os.path.lexists(path):
            record = load()
            _link_check(isinstance(record, dict) and type(record.get("expires")) is int)
            remaining = record["expires"] - time.time()
            _link_check(remaining <= _LINK_WINDOW)
            if remaining <= 0:
                if record != {"expires": 0}:
                    save({"expires": 0})
                record = None
        yield record, save


def _request_available(folder):
    if binding_exists(folder):
        previous = _link_binding(folder)
        _link_check(not previous["verified"] and previous["expires"] <= time.time())
        _link_check_previous(_link_config(folder, previous["client"]), previous)


def setup_request(folder: Path) -> str:
    """Return only a disposable public encryption key and its original deadline."""
    import sealed
    with _link_safe(), _request_store(folder) as (record, save):
        _request_available(folder)
        if record is None:
            record = {"expires": int(time.time()) + _LINK_WINDOW,
                      "key": sealed.generate_key().export_private(as_dict=True)}
            save(record)
        _link_check(set(record) == {"expires", "key"} and record["expires"] > time.time())
        key = sealed.jwk.JWK(**record["key"])
        _link_check(key.has_private)
        public = sealed.public_key(key.export_public(as_dict=True))
        encoded = base64.urlsafe_b64encode(_link_json(public.export_public(as_dict=True)))
        return "MAIR1." + str(record["expires"]) + "." + encoded.rstrip(b"=").decode("ascii")


def _open_invitation(key, wire):
    import sealed
    parts = wire.split(".")
    _link_check(key.has_private and len(parts) == 5 and not parts[1] and len(parts[0]) <= 1536)
    header = json.loads(_link_decode(parts[0]).decode("utf-8"), object_pairs_hook=_link_unique)
    _link_check(isinstance(header, dict) and set(header) == {"alg", "enc", "typ", "kid", "epk"}
                and header["alg"] == "ECDH-ES" and header["enc"] == "A256GCM"
                and header["typ"] == "myaiguy-invite-v1"
                and hmac.compare_digest(header["kid"], key.thumbprint()))
    ephemeral = sealed.public_key(header["epk"])
    _link_check(ephemeral.thumbprint() != key.thumbprint() and len(_link_decode(parts[2])) == 12
                and len(_link_decode(parts[3])) <= 4096 and len(_link_decode(parts[4])) == 16)
    packet = sealed.jwe.JWE(algs=["ECDH-ES", "A256GCM"])
    packet.deserialize(wire, key=key)
    return packet.payload.decode("ascii")


def pair_encrypted(folder: Path, reply: str, client_sha: str) -> str:
    """Only ciphertext crosses the tool boundary. Retrying never starts a second claim."""
    import sealed
    with _link_safe(), _request_store(folder) as (record, save):
        _link_check(record is not None and isinstance(reply, str) and len(reply) <= 8192
                    and reply.startswith("MAIE1."))
        digest = hashlib.sha256(reply.encode("ascii")).hexdigest()
        if "digest" in record:
            _link_check(hmac.compare_digest(record["digest"], digest))
            if "comparison" in record:
                # A lost console response can be retried without decrypting or claiming again.
                binding = _link_binding(folder)
                _link_check(not binding["verified"] and binding["client"] == client_sha
                            and binding["profile"] == record["profile"]
                            and binding["expires"] >= record["expires"] > time.time()
                            and re.fullmatch(r"[0-9A-F]{4}( [0-9A-F]{4}){2}", record["comparison"]))
                return record["comparison"]
        else:
            _request_available(folder)
        link = _open_invitation(sealed.jwk.JWK(**record["key"]), reply[6:])
        data = _link_parse(link, client_sha)
        expires = min(record["expires"], data["expires"])
        _link_check(expires > time.time())
        if "digest" not in record:
            # Bind a transient failure to this exact ciphertext before any network operation.
            save(dict(record, digest=digest, expires=expires))
        comparison = pair_sender(folder, link, client_sha)
        # Replace the key atomically. No copy of the invitation is needed in this record.
        save(dict(digest=digest, comparison=comparison, profile=sender_profile(folder), expires=expires))
        return comparison


def _link_wait(config, item):
    import assistant
    import cloud
    import storage
    root, origin, api = config
    folder, connection = _link_connection(root, item)
    if connection["verified"]:
        return
    _link_check(not item["verified"])
    invite = connection["invite"]
    # Hold only this profile while polling. Release all locks before calling the MCP tool.
    with storage._locked(folder):
        with cloud._session(*assistant._base(folder, origin, api, invite)) as (_, state, _):
            if state.get("assistant_bound") is True:
                return
            pending = state["pairing"]
            _link_check("token" not in state)
        with _link_deadline(item["expires"]) as deadline:
            uid, query = assistant._auth(api, pending["password"], False)
            _link_check(uid == pending["uid"])
            path = "/offers/" + invite + "/reply.json" + query
            while not deadline.is_set():
                reply = cloud._request(origin[8:], "GET", path)
                if reply is not None:
                    _link_check(isinstance(reply, str) and 300 <= len(reply) <= 8192)
                    _link_check(not deadline.is_set())
                    return item["expires"]
                deadline.wait(3)
            raise RuntimeError(_LINK_ERROR)


def finish_sender(folder: Path) -> bool:
    with _link_safe():
        item = _link_binding(folder)
        config = _link_config(folder, item["client"])
        import inbox_mcp
        import storage
        from contextlib import nullcontext
        expires = _link_wait(config, item)
        with storage._locked(config[0]), (_link_deadline(expires) if expires else nullcontext()):
            _link_check(_link_binding(folder) == item)
            # Only the verified kit can decrypt a reply, verify the phone and recheck the live grant.
            result = inbox_mcp.Inbox(item["profile"]).call("verify_connection", {})
            _link_check(result.get("connected") is True)
            if not item["verified"]:
                _link_save(folder / "pairing.json", dict(item, verified=True), replace=True)
            return True


if __name__ == "__main__":
    try:
        sys.exit(setup_main())
    except SetupError as problem:
        print(str(problem), file=sys.stderr)
    except ProxyConfigurationError:
        print("Check the sender host's proxy and TLS configuration.", file=sys.stderr)
    except (Exception, KeyboardInterrupt):
        print("Setup did not finish. Check the host, protected storage, link expiry and phone approval. "
              "Keep existing connections. If cloud setup is unavailable, run encryption locally on your "
              "Windows or Linux machine.", file=sys.stderr)
    sys.exit(1)
