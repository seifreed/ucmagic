"""Library tests for the v0 ("v3/alpha") endpoints."""

from collections.abc import Callable, Iterator
from typing import Any

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic
from ucmagic.errors import ApiError
from ucmagic.resources.v0 import iter_cursor

SHA = "a" * 64
GID = "genome-1"
CID = "cluster-1"
RID = "rule-1"
PID = "project-1"

type Call = Callable[[UCMagic], Any]

MASKS: dict[str, Any] = {"read_mask": ["_default", "labels"], "dynamic_mask": "a"}

GETS: list[tuple[Call, str]] = [
    (lambda c: c.v0.platform.get(), "/v0/platform"),
    (lambda c: c.v0.platform.capabilities(), "/v0/platform/capabilities"),
    (lambda c: c.v0.samples.avscan(SHA), f"/v0/samples/{SHA}/avscan"),
    (lambda c: c.v0.samples.cluster(SHA), f"/v0/samples/{SHA}/cluster"),
    (lambda c: c.v0.samples.rule(SHA), f"/v0/samples/{SHA}/rule"),
    (lambda c: c.v0.samples.verdict(SHA), f"/v0/samples/{SHA}/verdict"),
    (lambda c: c.v0.samples.details(SHA), f"/v0/samples/{SHA}/details"),
    (lambda c: c.v0.samples.pipeline(SHA), f"/v0/samples/{SHA}/pipeline"),
]

READS: list[tuple[Call, str]] = [
    (lambda c: c.v0.samples.get(SHA, **MASKS), f"/v0/samples/{SHA}"),
    (lambda c: c.v0.genes.get(SHA, **MASKS), f"/v0/genes/{SHA}"),
    (lambda c: c.v0.genomes.get(GID, **MASKS), f"/v0/genomes/{GID}"),
    (lambda c: c.v0.clusters.get(CID, **MASKS), f"/v0/clusters/{CID}"),
    (lambda c: c.v0.rules.get(RID, **MASKS), f"/v0/rules/{RID}"),
    (lambda c: c.v0.projects.get(PID, **MASKS), f"/v0/projects/{PID}"),
]

type Lister = Callable[..., Any]

LISTS: list[tuple[Callable[[UCMagic], tuple[Lister, Lister]], str]] = [
    (lambda c: (c.v0.samples.list, c.v0.samples.iter_all), "/v0/samples"),
    (
        lambda c: (c.v0.samples.list_clones, c.v0.samples.iter_clones),
        f"/v0/samples/{SHA}/clones",
    ),
    (
        lambda c: (c.v0.samples.list_functions, c.v0.samples.iter_functions),
        f"/v0/samples/{SHA}/functions",
    ),
    (
        lambda c: (c.v0.samples.list_genes, c.v0.samples.iter_genes),
        f"/v0/samples/{SHA}/genes",
    ),
    (
        lambda c: (c.v0.samples.list_labels, c.v0.samples.iter_labels),
        f"/v0/samples/{SHA}/labels",
    ),
    (
        lambda c: (c.v0.samples.list_similar, c.v0.samples.iter_similar),
        f"/v0/samples/{SHA}/similar",
    ),
    (
        lambda c: (c.v0.samples.list_strings, c.v0.samples.iter_strings),
        f"/v0/samples/{SHA}/strings",
    ),
    (
        lambda c: (c.v0.samples.list_children, c.v0.samples.iter_children),
        f"/v0/samples/{SHA}/children",
    ),
    (
        lambda c: (c.v0.samples.list_licenses, c.v0.samples.iter_licenses),
        f"/v0/samples/{SHA}/licenses",
    ),
    (
        lambda c: (c.v0.samples.list_projects, c.v0.samples.iter_projects),
        f"/v0/samples/{SHA}/projects",
    ),
    (
        lambda c: (
            c.v0.samples.list_vulnerabilities,
            c.v0.samples.iter_vulnerabilities,
        ),
        f"/v0/samples/{SHA}/vulnerabilities",
    ),
    (
        lambda c: (c.v0.projects.list_strains, c.v0.projects.iter_strains),
        f"/v0/projects/{PID}/strains",
    ),
    (lambda c: (c.v0.genes.list, c.v0.genes.iter_all), "/v0/genes"),
    (
        lambda c: (c.v0.genes.list_genomes, c.v0.genes.iter_genomes),
        f"/v0/genes/{SHA}/genomes",
    ),
    (
        lambda c: (c.v0.genes.list_samples, c.v0.genes.iter_samples),
        f"/v0/genes/{SHA}/samples",
    ),
    (lambda c: (c.v0.genomes.list, c.v0.genomes.iter_all), "/v0/genomes"),
    (
        lambda c: (c.v0.genomes.list_genes, c.v0.genomes.iter_genes),
        f"/v0/genomes/{GID}/genes",
    ),
    (
        lambda c: (c.v0.genomes.list_samples, c.v0.genomes.iter_samples),
        f"/v0/genomes/{GID}/samples",
    ),
    (
        lambda c: (c.v0.genomes.list_similar, c.v0.genomes.iter_similar),
        f"/v0/genomes/{GID}/similar",
    ),
    (lambda c: (c.v0.clusters.list, c.v0.clusters.iter_all), "/v0/clusters"),
    (
        lambda c: (c.v0.clusters.list_samples, c.v0.clusters.iter_samples),
        f"/v0/clusters/{CID}/samples",
    ),
    (
        lambda c: (
            c.v0.clusters.list_significant_genes,
            c.v0.clusters.iter_significant_genes,
        ),
        f"/v0/clusters/{CID}/significant-genes",
    ),
    (lambda c: (c.v0.rules.list, c.v0.rules.iter_all), "/v0/rules"),
    (
        lambda c: (c.v0.rules.list_matches, c.v0.rules.iter_matches),
        f"/v0/rules/{RID}/matches",
    ),
    (
        lambda c: (c.v0.projects.list_members, c.v0.projects.iter_members),
        f"/v0/projects/{PID}/members",
    ),
]

EXTRAS: list[tuple[Call, str, dict[str, str]]] = [
    (lambda c: c.v0.samples.list(scope="all"), "/v0/samples", {"scope": "all"}),
    (
        lambda c: c.v0.samples.list_genes(SHA, only_significant=True),
        f"/v0/samples/{SHA}/genes",
        {"only_significant": "true"},
    ),
    (
        lambda c: c.v0.genomes.list_genes(GID, only_significant=False),
        f"/v0/genomes/{GID}/genes",
        {"only_significant": "false"},
    ),
    (
        lambda c: c.v0.rules.list(from_sample=SHA, from_genome=GID),
        "/v0/rules",
        {"from": SHA, "from_genome": GID},
    ),
    (
        lambda c: c.v0.rules.list_matches(RID, outside_cluster=True),
        f"/v0/rules/{RID}/matches",
        {"outside_cluster": "true"},
    ),
    (
        lambda c: c.v0.projects.list_members(
            PID, member_type="sample", expand_mask="member"
        ),
        f"/v0/projects/{PID}/members",
        {"member_type": "sample", "expand_mask": "member"},
    ),
    (
        lambda c: c.v0.samples.list_vulnerabilities(SHA, severity=["critical", "high"]),
        f"/v0/samples/{SHA}/vulnerabilities",
        {"severity": "critical,high"},
    ),
    (
        lambda c: list(c.v0.samples.iter_vulnerabilities(SHA, severity=["low"])),
        f"/v0/samples/{SHA}/vulnerabilities",
        {"severity": "low"},
    ),
    (
        lambda c: list(c.v0.samples.iter_all(scope="all")),
        "/v0/samples",
        {"scope": "all"},
    ),
    (
        lambda c: list(c.v0.samples.iter_genes(SHA, only_significant=True)),
        f"/v0/samples/{SHA}/genes",
        {"only_significant": "true"},
    ),
    (
        lambda c: list(c.v0.genomes.iter_genes(GID, only_significant=True)),
        f"/v0/genomes/{GID}/genes",
        {"only_significant": "true"},
    ),
    (
        lambda c: list(c.v0.rules.iter_all(from_sample=SHA)),
        "/v0/rules",
        {"from": SHA},
    ),
    (
        lambda c: list(c.v0.rules.iter_matches(RID, outside_cluster=True)),
        f"/v0/rules/{RID}/matches",
        {"outside_cluster": "true"},
    ),
    (
        lambda c: list(c.v0.projects.iter_members(PID, member_type="gene")),
        f"/v0/projects/{PID}/members",
        {"member_type": "gene"},
    ),
]


def _ids(path: str) -> tuple[str, ...]:
    """Positional ids a list method needs, judging by its path."""
    return () if path.count("/") == 2 else (path.split("/")[3],)


@pytest.mark.parametrize(("call", "path"), GETS)
def test_plain_get(client: UCMagic, fake_api: FakeApi, call: Call, path: str) -> None:
    fake_api.queue({"data": {"ok": True}})
    assert call(client) == {"data": {"ok": True}}
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {}


@pytest.mark.parametrize(("call", "path"), READS)
def test_get_with_masks(
    client: UCMagic, fake_api: FakeApi, call: Call, path: str
) -> None:
    call(client)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {
        "read_mask": "_default,labels",
        "dynamic_mask": "a",
    }


@pytest.mark.parametrize(("pick", "path"), LISTS)
def test_list_one_page(
    client: UCMagic,
    fake_api: FakeApi,
    pick: Callable[[UCMagic], tuple[Lister, Lister]],
    path: str,
) -> None:
    page, _ = pick(client)
    fake_api.queue({"data": [1], "meta": {"has_more": True, "next_cursor": "n"}})
    envelope = page(
        *_ids(path),
        cursor="c1",
        limit=5,
        include_total=True,
        order_by=["-a", "b"],
        read_mask="*",
        dynamic_mask=["x"],
    )
    assert envelope["data"] == [1]
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {
        "cursor": "c1",
        "limit": "5",
        "include_total": "true",
        "order_by": "-a,b",
        "read_mask": "*",
        "dynamic_mask": "x",
    }


@pytest.mark.parametrize(("pick", "path"), LISTS)
def test_iterate_follows_cursors(
    client: UCMagic,
    fake_api: FakeApi,
    pick: Callable[[UCMagic], tuple[Lister, Lister]],
    path: str,
) -> None:
    _, every = pick(client)
    fake_api.queue({"data": [1, 2], "meta": {"has_more": True, "next_cursor": "n2"}})
    fake_api.queue({"data": [3], "meta": {"has_more": False, "next_cursor": None}})
    items: Iterator[Any] = every(*_ids(path), limit=2)
    assert list(items) == [1, 2, 3]
    assert [r.url.path for r in fake_api.requests] == [path, path]
    assert [dict(r.url.params) for r in fake_api.requests] == [
        {"limit": "2"},
        {"limit": "2", "cursor": "n2"},
    ]


@pytest.mark.parametrize(("call", "path", "query"), EXTRAS)
def test_list_extras(
    client: UCMagic, fake_api: FakeApi, call: Call, path: str, query: dict[str, str]
) -> None:
    fake_api.queue({"data": [], "meta": {"has_more": False}})
    call(client)
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query


def test_iterate_starts_at_given_cursor(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"data": [1], "meta": {"has_more": False}})
    assert list(client.v0.genes.iter_all(cursor="start")) == [1]
    assert fake_api.last_query() == {"cursor": "start"}


def test_iter_cursor_stops_without_next_cursor() -> None:
    seen: list[str | None] = []

    def fetch(cursor: str | None) -> Any:
        seen.append(cursor)
        return {"data": ["x"], "meta": {"has_more": True}}

    assert list(iter_cursor(fetch)) == ["x"]
    assert seen == [None]


def test_iter_cursor_handles_computing_payload() -> None:
    assert list(iter_cursor(lambda cursor: {"computing": True})) == []


def test_computing_payload_is_returned_as_is(
    client: UCMagic, fake_api: FakeApi
) -> None:
    fake_api.queue({"computing": True}, status=202)
    assert client.v0.samples.verdict(SHA) == {"computing": True}


def test_path_segments_are_quoted(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.samples.get("a/b")
    assert fake_api.last.url.raw_path == b"/v0/samples/a%2Fb"


def test_download_sample_returns_bytes(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"MZ\x90")
    assert client.v0.samples.download(SHA) == b"MZ\x90"
    assert fake_api.last.url.path == f"/v0/samples/{SHA}/download"


def test_download_rule_returns_bytes(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"rule x {}", content_type="text/plain")
    assert client.v0.rules.download(RID) == b"rule x {}"
    assert fake_api.last.url.path == f"/v0/rules/{RID}/download"


def test_run_pipeline_defaults_to_empty_object(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.v0.samples.run_pipeline(SHA)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v0/samples/{SHA}/pipeline"
    assert fake_api.last_json() == {}


def test_run_pipeline_sends_options(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.samples.run_pipeline(SHA, {"force": True})
    assert fake_api.last_json() == {"force": True}


def test_update_project(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.projects.update(PID, name="renamed")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v0/projects/{PID}"
    assert fake_api.last_query() == {}
    assert fake_api.last_json() == {"name": "renamed"}


def test_delete_project(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.projects.delete(PID)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v0/projects/{PID}"
    assert fake_api.last_query() == {}


def test_delete_project_with_force(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.projects.delete(PID, force=True)
    assert fake_api.last_query() == {"force": "true"}


def test_remove_project_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.projects.remove_member(PID, "sample", SHA, force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v0/projects/{PID}/members/sample/{SHA}"
    assert fake_api.last_query() == {"force": "true"}


def test_problem_json_error(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"title": "Unauthorized", "detail": "no token"}, status=401)
    with pytest.raises(ApiError) as info:
        client.v0.platform.get()
    assert info.value.status == 401


def test_get_function(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.samples.get_function(SHA, "0x1027", expand_mask="gene", read_mask="*")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v0/samples/{SHA}/functions/0x1027"
    assert fake_api.last_query() == {"read_mask": "*", "expand_mask": "gene"}


def test_get_function_quotes_the_offset(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.samples.get_function(SHA, "a/b")
    assert fake_api.last.url.raw_path == f"/v0/samples/{SHA}/functions/a%2Fb".encode()
    assert fake_api.last_query() == {}


def test_search_samples(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"data": [{"sample_hash": SHA}]})
    found = client.v0.samples.search(
        (SHA, "ff97"), expand_mask=["projects", "children"], dynamic_mask="clone_count"
    )
    assert found == {"data": [{"sample_hash": SHA}]}
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v0/samples/search"
    assert fake_api.last_json() == {"sample_hashes": [SHA, "ff97"]}
    assert fake_api.last_query() == {
        "dynamic_mask": "clone_count",
        "expand_mask": "projects,children",
    }


def test_requeue_samples(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.samples.requeue([SHA])
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v0/samples/requeue"
    assert fake_api.last_json() == {"sample_hashes": [SHA]}
    assert fake_api.last_query() == {}


def test_search_projects(client: UCMagic, fake_api: FakeApi) -> None:
    client.v0.projects.search([PID, "p2"])
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v0/projects/search"
    assert fake_api.last_json() == {"project_ids": [PID, "p2"]}


def test_computing_list_is_returned_as_is(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"computing": True}, status=202)
    assert client.v0.samples.list_vulnerabilities(SHA) == {"computing": True}
