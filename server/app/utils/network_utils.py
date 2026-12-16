import socket
from typing import Any
from urllib.parse import urlparse


class NetworkUtils:

    @staticmethod
    def get_local_ip() -> str:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        try:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"
        finally:
            sock.close()

    @staticmethod
    def get_hostname() -> str:
        return socket.gethostname()

    @staticmethod
    def is_port_available(
        host: str = "127.0.0.1",
        port: int = 5000,
    ) -> bool:

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            try:
                sock.bind((host, port))
                return True
            except OSError:
                return False

    @staticmethod
    def check_connection(
        host: str,
        port: int,
        timeout: float = 3.0,
    ) -> bool:

        try:
            with socket.create_connection(
                (host, port),
                timeout=timeout,
            ):
                return True
        except (OSError, TimeoutError):
            return False

    @staticmethod
    def parse_address(address: str) -> dict[str, Any]:
        parsed = urlparse(
            address if "://" in address else f"tcp://{address}"
        )

        return {
            "scheme": parsed.scheme,
            "host": parsed.hostname,
            "port": parsed.port,
        }

    @staticmethod
    def get_socket_address(
        host: str,
        port: int,
    ) -> tuple[str, int]:
        return host, int(port)

    @staticmethod
    def get_network_info() -> dict[str, Any]:
        return {
            "hostname": NetworkUtils.get_hostname(),
            "local_ip": NetworkUtils.get_local_ip(),
        }