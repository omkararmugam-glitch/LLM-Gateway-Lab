import asyncio

import httpx
from typer.testing import CliRunner

import cli.main as cli
from app.config import cfg
from load_testing.async_load_test import server


async def smoke():
    async with server() as c:

        def invoke():
            cli.client = lambda: httpx.Client(
                base_url=str(c.base_url),
                headers={"Authorization": "Bearer " + cfg.gateway_key.get_secret_value()},
                trust_env=False,
            )
            for command, input, marker in [
                (["status"], None, "remaining_tokens"),
                (["models"], None, "mock-strong"),
                (["chat", "--stream"], "hello\n/exit\n", "mock-cheap"),
                (["chat"], "test\n/exit\n", "mock-cheap"),
                (["summary"], None, "cascade"),
            ]:
                result = CliRunner().invoke(cli.app, command, input=input)
                assert result.exit_code == 0 and marker in result.output, (
                    result.exception,
                    result.output,
                )

        await asyncio.to_thread(invoke)


asyncio.run(smoke())
