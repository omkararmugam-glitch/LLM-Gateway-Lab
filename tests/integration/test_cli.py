from typer.testing import CliRunner

import cli.main as cli


def test_cli(client, monkeypatch):
    from contextlib import nullcontext

    monkeypatch.setattr(cli, "client", lambda: nullcontext(client))
    for args in [
        ["chat", "--stream", "--router", "cascade"],
        ["chat", "--no-cache"],
        ["status"],
        ["models"],
        ["usage"],
    ]:
        result = CliRunner().invoke(cli.app, args, input="hello\n/exit\n")
        assert result.exit_code == 0 and "SIMULATED" in result.output
        if args[0] == "chat":
            assert "mock-cheap" in result.output
