import json

import httpx
from httpx import AsyncClient as HTTPClient
import pytest

from pilot.azure_cli import main


def test_default_stays_deterministic_even_with_service_azure_mode(monkeypatch, capsys):
    monkeypatch.setenv("PROPOSAL_MODE", "azure")
    monkeypatch.setattr("pilot.azure_cli.AzureProposer", lambda: pytest.fail("Azure selected without flag"))
    monkeypatch.setattr("sys.argv", ["azure_cli"])
    main()
    report = json.loads(capsys.readouterr().out)
    assert report["proposal_mode"] == "deterministic" and len(report["results"]) == 3


@pytest.mark.parametrize("status", [200, 503])
def test_no_mock_routes_existing_adapter_without_fallback(monkeypatch, capsys, status):
    for name, value in {
        "AZURE_OPENAI_ENDPOINT": "https://example.invalid",
        "AZURE_OPENAI_DEPLOYMENT": "synthetic-chat",
        "AZURE_OPENAI_API_KEY": "synthetic-test-key",
    }.items():
        monkeypatch.setenv(name, value)
    requests = []
    def handler(request):
        requests.append(request)
        if status != 200:
            return httpx.Response(status)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(
            {"operation": "abstain", "target": "", "quote": ""})}}]})
    monkeypatch.setattr("pilot.azure.httpx.AsyncClient",
                        lambda **kwargs: HTTPClient(transport=httpx.MockTransport(handler), **kwargs))
    monkeypatch.setattr("sys.argv", ["azure_cli", "--no-mock"])
    main()
    report = json.loads(capsys.readouterr().out)
    assert report["proposal_mode"] == "azure"
    assert len(requests) == 1
    assert requests[0].url.path == "/openai/deployments/synthetic-chat/chat/completions"
    if status == 503:
        assert any(row["reason_code"] == "PROVIDER_UNAVAILABLE" and row["status"] == "failed"
                   for row in report["results"])
    else:
        assert any(row["status"] == "abstained" for row in report["results"])


def test_no_mock_missing_config_fails_without_network(monkeypatch, capsys):
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.setattr("pilot.azure.httpx.AsyncClient", lambda **_: pytest.fail("Network client created"))
    monkeypatch.setattr("sys.argv", ["azure_cli", "--no-mock"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert json.loads(capsys.readouterr().out)["reason_code"] == "AZURE_CONFIGURATION_INVALID"


def test_no_mock_rejects_deterministic_fault_injection(monkeypatch, capsys):
    monkeypatch.setattr("pilot.azure_cli.AzureProposer", lambda: pytest.fail("Azure constructed"))
    monkeypatch.setattr("sys.argv", ["azure_cli", "--no-mock", "--scenario", "forbidden-operation"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
    assert "deterministic fault injection" in capsys.readouterr().err
