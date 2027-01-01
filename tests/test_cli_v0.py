"""CLI tests for `ucmagic v0`."""

import json

import pytest

from tests.conftest import FakeApi, RunCli

SHA = "b" * 64
PAGE_FLAGS = (
    "--cursor",
    "c1",
    "--limit",
    "3",
    "--include-total",
    "--order-by=-name",
    "--read-mask",
    "*",
    "--dynamic-mask",
    "similar_count",
)
PAGE_QUERY = {
    "cursor": "c1",
    "limit": "3",
    "include_total": "true",
    "order_by": "-name",
    "read_mask": "*",
    "dynamic_mask": "similar_count",
}

PLAIN: list[tuple[tuple[str, ...], str]] = [
    (("platform", "get"), "/v0/platform"),
    (("platform", "capabilities"), "/v0/platform/capabilities"),
    (("samples", "avscan", SHA), f"/v0/samples/{SHA}/avscan"),
    (("samples", "cluster", SHA), f"/v0/samples/{SHA}/cluster"),
    (("samples", "rule", SHA), f"/v0/samples/{SHA}/rule"),
    (("samples", "verdict", SHA), f"/v0/samples/{SHA}/verdict"),
    (("samples", "details", SHA), f"/v0/samples/{SHA}/details"),
    (("samples", "pipeline", SHA), f"/v0/samples/{SHA}/pipeline"),
]

READS: list[tuple[tuple[str, ...], str]] = [
    (("samples", "get", SHA), f"/v0/samples/{SHA}"),
    (("genes", "get", "g1"), "/v0/genes/g1"),
    (("genomes", "get", "gn1"), "/v0/genomes/gn1"),
    (("clusters", "get", "c1"), "/v0/clusters/c1"),
    (("rules", "get", "r1"), "/v0/rules/r1"),
    (("projects", "get", "p1"), "/v0/projects/p1"),
]

LISTS: list[tuple[tuple[str, ...], str]] = [
    (("samples", "list"), "/v0/samples"),
    (("samples", "list-clones", SHA), f"/v0/samples/{SHA}/clones"),
    (("samples", "list-functions", SHA), f"/v0/samples/{SHA}/functions"),
    (("samples", "list-genes", SHA), f"/v0/samples/{SHA}/genes"),
    (("samples", "list-labels", SHA), f"/v0/samples/{SHA}/labels"),
    (("samples", "list-similar", SHA), f"/v0/samples/{SHA}/similar"),
    (("samples", "list-strings", SHA), f"/v0/samples/{SHA}/strings"),
    (("samples", "list-children", SHA), f"/v0/samples/{SHA}/children"),
    (("samples", "list-licenses", SHA), f"/v0/samples/{SHA}/licenses"),
    (("samples", "list-projects", SHA), f"/v0/samples/{SHA}/projects"),
    (
        ("samples", "list-vulnerabilities", SHA),
        f"/v0/samples/{SHA}/vulnerabilities",
    ),
    (("projects", "list-strains", "p1"), "/v0/projects/p1/strains"),
    (("genes", "list"), "/v0/genes"),
    (("genes", "list-genomes", "g1"), "/v0/genes/g1/genomes"),
    (("genes", "list-samples", "g1"), "/v0/genes/g1/samples"),
    (("genomes", "list"), "/v0/genomes"),
    (("genomes", "list-genes", "gn1"), "/v0/genomes/gn1/genes"),
    (("genomes", "list-samples", "gn1"), "/v0/genomes/gn1/samples"),
    (("genomes", "list-similar", "gn1"), "/v0/genomes/gn1/similar"),
    (("clusters", "list"), "/v0/clusters"),
    (("clusters", "list-samples", "c1"), "/v0/clusters/c1/samples"),
    (
        ("clusters", "list-significant-genes", "c1"),
        "/v0/clusters/c1/significant-genes",
    ),
    (("rules", "list"), "/v0/rules"),
    (("rules", "list-matches", "r1"), "/v0/rules/r1/matches"),
    (("projects", "list-members", "p1"), "/v0/projects/p1/members"),
]

EXTRAS: list[tuple[tuple[str, ...], dict[str, str]]] = [
    (("samples", "list", "--scope", "all"), {"scope": "all"}),
    (
        ("samples", "list-genes", SHA, "--only-significant"),
        {"only_significant": "true"},
    ),
    (
        ("genomes", "list-genes", "gn1", "--only-significant"),
        {"only_significant": "true"},
    ),
    (
        ("rules", "list", "--from-sample", SHA, "--from-genome", "gn1"),
        {"from": SHA, "from_genome": "gn1"},
    ),
    (("rules", "list-matches", "r1", "--outside-cluster"), {"outside_cluster": "true"}),
    (
        ("samples", "list-vulnerabilities", SHA, "--severity", "critical,,high"),
        {"severity": "critical,high"},
    ),
    (
        (
            "projects",
            "list-members",
            "p1",
            "--member-type",
            "sample",
            "--expand-mask",
            "member",
        ),
        {"member_type": "sample", "expand_mask": "member"},
    ),
]


@pytest.mark.parametrize(("argv", "path"), PLAIN)
def test_plain_get(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    fake_api.queue({"data": {"name": "magic"}})
    result = cli("v0", *argv)
    assert result.code == 0
    assert json.loads(result.stdout) == {"name": "magic"}
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {}


@pytest.mark.parametrize(("argv", "path"), READS)
def test_get_with_masks(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    flags = ("--read-mask", "_default,labels", "--dynamic-mask", "clone_count")
    assert cli("v0", *argv, *flags).code == 0
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {
        "read_mask": "_default,labels",
        "dynamic_mask": "clone_count",
    }


@pytest.mark.parametrize(("argv", "path"), READS)
def test_get_without_masks(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    assert cli("v0", *argv).code == 0
    assert fake_api.last_query() == {}


@pytest.mark.parametrize(("argv", "path"), LISTS)
def test_list_one_page(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    envelope = {"data": [{"id": 1}], "meta": {"has_more": True, "next_cursor": "n"}}
    fake_api.queue(envelope)
    result = cli("v0", *argv, *PAGE_FLAGS)
    assert result.code == 0
    assert json.loads(result.stdout) == envelope["data"]
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == PAGE_QUERY


@pytest.mark.parametrize(("argv", "path"), LISTS)
def test_list_all_follows_cursors(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    fake_api.queue(
        {"data": [{"id": 1}], "meta": {"has_more": True, "next_cursor": "n"}}
    )
    fake_api.queue({"data": [{"id": 2}], "meta": {"has_more": False}})
    result = cli("v0", *argv, "--all", "-o", "json")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": 1}, {"id": 2}]
    assert [dict(r.url.params) for r in fake_api.requests] == [{}, {"cursor": "n"}]


@pytest.mark.parametrize(("argv", "query"), EXTRAS)
def test_list_extras(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], query: dict[str, str]
) -> None:
    assert cli("v0", *argv).code == 0
    assert fake_api.last_query() == query


@pytest.mark.parametrize(
    ("argv", "path"),
    [
        (("samples", "download", SHA), f"/v0/samples/{SHA}/download"),
        (("rules", "download", "r1"), "/v0/rules/r1/download"),
    ],
)
def test_download_writes_raw_bytes(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...], path: str
) -> None:
    fake_api.queue(content=b"\x00raw")
    result = cli("v0", *argv)
    assert result.code == 0
    assert result.stdout_bytes == b"\x00raw"
    assert fake_api.last.url.path == path


def test_run_pipeline_default_body(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("v0", "samples", "run-pipeline", SHA).code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v0/samples/{SHA}/pipeline"
    assert fake_api.last_json() == {}


def test_run_pipeline_with_options(cli: RunCli, fake_api: FakeApi) -> None:
    cli("v0", "samples", "run-pipeline", SHA, "--options", '{"stage": "all"}')
    assert fake_api.last_json() == {"stage": "all"}


@pytest.mark.parametrize("options", ["{bad", "[1, 2]"])
def test_run_pipeline_rejects_invalid_options(
    cli: RunCli, capsys: pytest.CaptureFixture[str], options: str
) -> None:
    with pytest.raises(SystemExit) as info:
        cli("v0", "samples", "run-pipeline", SHA, "--options", options)
    assert info.value.code == 2
    assert "--options" in capsys.readouterr().err


def test_update_project(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("v0", "projects", "update", "p1", "--name", "renamed").code == 0
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v0/projects/p1"
    assert fake_api.last_json() == {"name": "renamed"}


@pytest.mark.parametrize(
    ("flags", "query"), [((), {}), (("--force",), {"force": "true"})]
)
def test_delete_project(
    cli: RunCli, fake_api: FakeApi, flags: tuple[str, ...], query: dict[str, str]
) -> None:
    assert cli("v0", "projects", "delete", "p1", *flags).code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v0/projects/p1"
    assert fake_api.last_query() == query


@pytest.mark.parametrize(
    ("flags", "query"), [((), {}), (("--force",), {"force": "true"})]
)
def test_remove_project_member(
    cli: RunCli, fake_api: FakeApi, flags: tuple[str, ...], query: dict[str, str]
) -> None:
    argv = ("v0", "projects", "remove-member", "p1", "sample", SHA, *flags)
    assert cli(*argv).code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v0/projects/p1/members/sample/{SHA}"
    assert fake_api.last_query() == query


def test_problem_json_error_is_reported(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"title": "Not Found", "detail": "no such sample"}, status=404)
    result = cli("v0", "samples", "get", SHA)
    assert result.code == 1
    assert "no such sample" in result.stderr


def test_toon_output(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"data": {"name": "magic"}})
    result = cli("v0", "platform", "get", "-o", "toon")
    assert result.code == 0
    assert "magic" in result.stdout


def test_get_function(cli: RunCli, fake_api: FakeApi) -> None:
    argv = ("samples", "get-function", SHA, "0x1027", "--expand-mask", "gene")
    assert cli("v0", *argv, "--read-mask", "*").code == 0
    assert fake_api.last.url.path == f"/v0/samples/{SHA}/functions/0x1027"
    assert fake_api.last_query() == {"read_mask": "*", "expand_mask": "gene"}


def test_search_samples(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"data": [{"sample_hash": SHA}]})
    result = cli("v0", "samples", "search", SHA, "ff97", "--expand-mask", "projects")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"sample_hash": SHA}]
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v0/samples/search"
    assert fake_api.last_json() == {"sample_hashes": [SHA, "ff97"]}
    assert fake_api.last_query() == {"expand_mask": "projects"}


def test_requeue_samples(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("v0", "samples", "requeue", SHA).code == 0
    assert fake_api.last.url.path == "/v0/samples/requeue"
    assert fake_api.last_json() == {"sample_hashes": [SHA]}


def test_search_projects(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("v0", "projects", "search", "p1", "p2").code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v0/projects/search"
    assert fake_api.last_json() == {"project_ids": ["p1", "p2"]}


def test_computing_reply_is_printed(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"computing": True}, status=202)
    result = cli("v0", "samples", "verdict", SHA)
    assert result.code == 0
    assert json.loads(result.stdout) == {"computing": True}
