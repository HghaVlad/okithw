import os
import time
import pytest
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from pathlib import Path
from shutil import which
from uuid import uuid4

from ru.hse.client.Client import Client


def _wait_for_server(process, log_path: Path, timeout_s: float = 12) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if b"Server is running on" in log_path.read_bytes():
            return
        if process.poll() is not None:
            break
        time.sleep(0.1)

    log = log_path.read_text(encoding="utf-8", errors="replace")
    pytest.fail(f"Java server did not become ready:\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        java = which("java")
        if java is None:
            pytest.fail("Java executable was not found on PATH")

        log_path = tmp_path_factory.mktemp("java-server") / "server.log"
        with log_path.open("wb") as log:
            process = Popen(
                [str(Path(java).resolve()), "-jar", jar_path.name],
                cwd=server_dir,
                stdin=PIPE,
                stdout=log,
                stderr=STDOUT,
                text=True,
            )
        try:
            _wait_for_server(process, log_path)
            yield "local-server"
        finally:
            if process.poll() is None:
                try:
                    process.communicate("stop\n", timeout=5)
                except TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        account_suffix = uuid4().hex[:12]
        login = f"loginRegisterCorrect_{account_suffix}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        account_suffix = uuid4().hex[:12]
        login = f"loginCorrectForRelogin_{account_suffix}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)
