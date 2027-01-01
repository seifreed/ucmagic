"""V0 ("v3/alpha") endpoints, served under ``/v0``.

Reverse-engineered from the web app, not from a published spec. Conventions
that differ from v2:

- Lists use cursor pagination: responses look like
  ``{"data": [...], "meta": {"has_more", "next_cursor", "total"}}``; pass
  ``meta.next_cursor`` back as ``cursor`` for the next page, or use the
  ``iter_*`` generators, which follow the cursors for you.
- Errors are RFC 7807 ``application/problem+json``; the transport raises
  them as :class:`ucmagic.errors.ApiError`.
- ``sample_hash`` is the sha256; a sha1 also works as a lookup. Sequence
  query values are sent comma-joined.
- An endpoint still computing its answer may reply ``202`` with
  ``{"computing": true}`` and a ``Retry-After`` header. That payload is
  returned as-is: the library never sleeps or retries, the caller decides
  when to ask again. An ``iter_*`` generator that receives it yields nothing.
"""

from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import Any, TypedDict, Unpack
from urllib.parse import quote

from ucmagic.resources.base import Resource
from ucmagic.transport import Requester


class V0ReadOptions(TypedDict, total=False):
    """Field selection accepted by the v0 detail endpoints.

    Masks accept a comma separated string or a sequence.
    """

    read_mask: str | Sequence[str]
    dynamic_mask: str | Sequence[str]


class V0ListOptions(V0ReadOptions, total=False):
    """Cursor pagination parameters accepted by every v0 list endpoint.

    ``order_by`` accepts a comma separated string or a sequence.
    """

    cursor: str
    limit: int
    include_total: bool
    order_by: str | Sequence[str]


def iter_cursor(
    fetch: Callable[[str | None], Any], start: str | None = None
) -> Iterator[Any]:
    """Yield every item of a cursor-paginated v0 list.

    ``fetch`` receives the cursor (``None`` for the first page) and returns an
    envelope; iteration stops when ``meta.has_more`` is false or no
    ``next_cursor`` is given.
    """
    cursor = start
    while True:
        envelope = fetch(cursor)
        yield from envelope.get("data") or []
        meta = envelope.get("meta") or {}
        cursor = meta.get("next_cursor")
        if not meta.get("has_more") or not cursor:
            return


def _segment(value: str) -> str:
    return quote(value, safe="")


class _V0Area(Resource):
    """Shared request helpers for one area of the v0 API."""

    def _get(self, path: str, query: Mapping[str, object] | None = None) -> Any:
        return self._requester.request("GET", path, query=query, service="v0")

    def _post(
        self, path: str, body: Any, query: Mapping[str, object] | None = None
    ) -> Any:
        return self._requester.request(
            "POST", path, query=query, json=body, service="v0"
        )

    def _list(
        self, path: str, options: V0ListOptions, extras: Mapping[str, object]
    ) -> Any:
        return self._get(path, {**options, **extras})

    def _iter(
        self, path: str, options: V0ListOptions, extras: Mapping[str, object]
    ) -> Iterator[Any]:
        query = {**options, **extras}
        return iter_cursor(
            lambda cursor: self._get(path, query | {"cursor": cursor}),
            options.get("cursor"),
        )


class V0PlatformResource(_V0Area):
    """Platform information."""

    def get(self) -> Any:
        """Get platform information."""
        return self._get("/platform")

    def capabilities(self) -> Any:
        """Get the operations the platform supports."""
        return self._get("/platform/capabilities")


def _sample_path(sample_hash: str, tail: str = "") -> str:
    return f"/samples/{_segment(sample_hash)}{tail}"


class V0SamplesResource(_V0Area):
    """Samples (files) and their analysis results."""

    def list(
        self, *, scope: str | None = None, **options: Unpack[V0ListOptions]
    ) -> Any:
        """List one page of samples, optionally within a scope such as ``all``."""
        return self._list("/samples", options, {"scope": scope})

    def iter_all(
        self, *, scope: str | None = None, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every sample, following the cursors."""
        return self._iter("/samples", options, {"scope": scope})

    def get(self, sample_hash: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a sample's details."""
        return self._get(_sample_path(sample_hash), options)

    def avscan(self, sample_hash: str) -> Any:
        """Get a sample's antivirus scan results."""
        return self._get(_sample_path(sample_hash, "/avscan"))

    def cluster(self, sample_hash: str) -> Any:
        """Get the cluster a sample belongs to."""
        return self._get(_sample_path(sample_hash, "/cluster"))

    def rule(self, sample_hash: str) -> Any:
        """Get the rule generated for a sample."""
        return self._get(_sample_path(sample_hash, "/rule"))

    def verdict(self, sample_hash: str) -> Any:
        """Get a sample's verdict."""
        return self._get(_sample_path(sample_hash, "/verdict"))

    def list_clones(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a sample's clones."""
        return self._list(_sample_path(sample_hash, "/clones"), options, {})

    def iter_clones(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every clone of a sample."""
        return self._iter(_sample_path(sample_hash, "/clones"), options, {})

    def list_functions(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a sample's functions."""
        return self._list(_sample_path(sample_hash, "/functions"), options, {})

    def iter_functions(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every function of a sample."""
        return self._iter(_sample_path(sample_hash, "/functions"), options, {})

    def list_genes(
        self,
        sample_hash: str,
        *,
        only_significant: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of a sample's genes."""
        extras = {"only_significant": only_significant}
        return self._list(_sample_path(sample_hash, "/genes"), options, extras)

    def iter_genes(
        self,
        sample_hash: str,
        *,
        only_significant: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every gene of a sample."""
        extras = {"only_significant": only_significant}
        return self._iter(_sample_path(sample_hash, "/genes"), options, extras)

    def list_labels(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a sample's labels."""
        return self._list(_sample_path(sample_hash, "/labels"), options, {})

    def iter_labels(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every label of a sample."""
        return self._iter(_sample_path(sample_hash, "/labels"), options, {})

    def list_similar(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of samples similar to a sample."""
        return self._list(_sample_path(sample_hash, "/similar"), options, {})

    def iter_similar(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every sample similar to a sample."""
        return self._iter(_sample_path(sample_hash, "/similar"), options, {})

    def list_strings(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a sample's strings."""
        return self._list(_sample_path(sample_hash, "/strings"), options, {})

    def iter_strings(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every string of a sample."""
        return self._iter(_sample_path(sample_hash, "/strings"), options, {})

    def list_children(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a sample's children (e.g. extracted or derived files)."""
        return self._list(_sample_path(sample_hash, "/children"), options, {})

    def iter_children(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every child of a sample."""
        return self._iter(_sample_path(sample_hash, "/children"), options, {})

    def list_licenses(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of the licenses found in a sample."""
        return self._list(_sample_path(sample_hash, "/licenses"), options, {})

    def iter_licenses(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every license found in a sample."""
        return self._iter(_sample_path(sample_hash, "/licenses"), options, {})

    def list_projects(self, sample_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of the projects a sample belongs to."""
        return self._list(_sample_path(sample_hash, "/projects"), options, {})

    def iter_projects(
        self, sample_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every project a sample belongs to."""
        return self._iter(_sample_path(sample_hash, "/projects"), options, {})

    def list_vulnerabilities(
        self,
        sample_hash: str,
        *,
        severity: Sequence[str] | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of a sample's vulnerabilities.

        ``severity`` keeps only some levels (``critical``, ``high``,
        ``medium``, ``low``, ``negligible``, ``unknown``).
        """
        path = _sample_path(sample_hash, "/vulnerabilities")
        return self._list(path, options, {"severity": severity})

    def iter_vulnerabilities(
        self,
        sample_hash: str,
        *,
        severity: Sequence[str] | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every vulnerability of a sample."""
        path = _sample_path(sample_hash, "/vulnerabilities")
        return self._iter(path, options, {"severity": severity})

    def get_function(
        self,
        sample_hash: str,
        function_offset: str,
        *,
        expand_mask: str | Sequence[str] | None = None,
        **options: Unpack[V0ReadOptions],
    ) -> Any:
        """Get one function of a sample by its hex offset (e.g. ``0x1027``).

        ``expand_mask="gene"`` embeds the function's gene.
        """
        path = _sample_path(sample_hash, f"/functions/{_segment(function_offset)}")
        return self._get(path, {**options, "expand_mask": expand_mask})

    def details(self, sample_hash: str) -> Any:
        """Get a sample's file-format details."""
        return self._get(_sample_path(sample_hash, "/details"))

    def pipeline(self, sample_hash: str) -> Any:
        """Get the state of a sample's analysis pipeline, phase by phase."""
        return self._get(_sample_path(sample_hash, "/pipeline"))

    def search(
        self,
        sample_hashes: Sequence[str],
        *,
        expand_mask: str | Sequence[str] | None = None,
        **options: Unpack[V0ReadOptions],
    ) -> Any:
        """Look up several samples at once by hash (sha256, sha1 or md5).

        ``expand_mask`` may embed ``projects`` and ``children``.
        """
        return self._post(
            "/samples/search",
            {"sample_hashes": list(sample_hashes)},
            {**options, "expand_mask": expand_mask},
        )

    def requeue(self, sample_hashes: Sequence[str]) -> Any:
        """Requeue several samples for analysis.

        The body (``sample_hashes``) is inferred from :meth:`search`; the live
        API answers 501 for now.
        """
        return self._post("/samples/requeue", {"sample_hashes": list(sample_hashes)})

    def download(self, sample_hash: str) -> Any:
        """Download a sample's binary (returns bytes)."""
        return self._get(_sample_path(sample_hash, "/download"))

    def run_pipeline(
        self, sample_hash: str, options: Mapping[str, Any] | None = None
    ) -> Any:
        """Run the analysis pipeline on a sample.

        ``options`` is sent as the JSON body (``{}`` when omitted); its fields
        are not known from the web app.
        """
        return self._post(_sample_path(sample_hash, "/pipeline"), dict(options or {}))


def _gene_path(gene_hash: str, tail: str = "") -> str:
    return f"/genes/{_segment(gene_hash)}{tail}"


class V0GenesResource(_V0Area):
    """Genes (shared code) and where they occur."""

    def list(self, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of genes."""
        return self._list("/genes", options, {})

    def iter_all(self, **options: Unpack[V0ListOptions]) -> Iterator[Any]:
        """Iterate every gene, following the cursors."""
        return self._iter("/genes", options, {})

    def get(self, gene_hash: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a gene's details."""
        return self._get(_gene_path(gene_hash), options)

    def list_genomes(self, gene_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of the genomes containing a gene."""
        return self._list(_gene_path(gene_hash, "/genomes"), options, {})

    def iter_genomes(
        self, gene_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every genome containing a gene."""
        return self._iter(_gene_path(gene_hash, "/genomes"), options, {})

    def list_samples(self, gene_hash: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of the samples containing a gene."""
        return self._list(_gene_path(gene_hash, "/samples"), options, {})

    def iter_samples(
        self, gene_hash: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every sample containing a gene."""
        return self._iter(_gene_path(gene_hash, "/samples"), options, {})


def _genome_path(genome_id: str, tail: str = "") -> str:
    return f"/genomes/{_segment(genome_id)}{tail}"


class V0GenomesResource(_V0Area):
    """Genomes (sets of genes) and their relations."""

    def list(self, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of genomes."""
        return self._list("/genomes", options, {})

    def iter_all(self, **options: Unpack[V0ListOptions]) -> Iterator[Any]:
        """Iterate every genome, following the cursors."""
        return self._iter("/genomes", options, {})

    def get(self, genome_id: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a genome's details."""
        return self._get(_genome_path(genome_id), options)

    def list_genes(
        self,
        genome_id: str,
        *,
        only_significant: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of a genome's genes."""
        extras = {"only_significant": only_significant}
        return self._list(_genome_path(genome_id, "/genes"), options, extras)

    def iter_genes(
        self,
        genome_id: str,
        *,
        only_significant: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every gene of a genome."""
        extras = {"only_significant": only_significant}
        return self._iter(_genome_path(genome_id, "/genes"), options, extras)

    def list_samples(self, genome_id: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of the samples with a genome."""
        return self._list(_genome_path(genome_id, "/samples"), options, {})

    def iter_samples(
        self, genome_id: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every sample with a genome."""
        return self._iter(_genome_path(genome_id, "/samples"), options, {})

    def list_similar(self, genome_id: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of genomes similar to a genome."""
        return self._list(_genome_path(genome_id, "/similar"), options, {})

    def iter_similar(
        self, genome_id: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every genome similar to a genome."""
        return self._iter(_genome_path(genome_id, "/similar"), options, {})


def _cluster_path(cluster_id: str, tail: str = "") -> str:
    return f"/clusters/{_segment(cluster_id)}{tail}"


class V0ClustersResource(_V0Area):
    """Clusters of related samples."""

    def list(self, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of clusters."""
        return self._list("/clusters", options, {})

    def iter_all(self, **options: Unpack[V0ListOptions]) -> Iterator[Any]:
        """Iterate every cluster, following the cursors."""
        return self._iter("/clusters", options, {})

    def get(self, cluster_id: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a cluster's details."""
        return self._get(_cluster_path(cluster_id), options)

    def list_samples(self, cluster_id: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a cluster's samples."""
        return self._list(_cluster_path(cluster_id, "/samples"), options, {})

    def iter_samples(
        self, cluster_id: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every sample of a cluster."""
        return self._iter(_cluster_path(cluster_id, "/samples"), options, {})

    def list_significant_genes(
        self, cluster_id: str, **options: Unpack[V0ListOptions]
    ) -> Any:
        """List one page of a cluster's significant genes."""
        path = _cluster_path(cluster_id, "/significant-genes")
        return self._list(path, options, {})

    def iter_significant_genes(
        self, cluster_id: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every significant gene of a cluster."""
        path = _cluster_path(cluster_id, "/significant-genes")
        return self._iter(path, options, {})


def _rule_path(rule_id: str, tail: str = "") -> str:
    return f"/rules/{_segment(rule_id)}{tail}"


def _rule_filters(
    from_sample: str | None, from_genome: str | None
) -> dict[str, object]:
    return {"from": from_sample, "from_genome": from_genome}


class V0RulesResource(_V0Area):
    """Detection rules and their matches."""

    def list(
        self,
        *,
        from_sample: str | None = None,
        from_genome: str | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of rules, optionally those from a sample or genome.

        ``from_sample`` is sent as the ``from`` query parameter; both filters
        are inferred from the web app's routes.
        """
        extras = _rule_filters(from_sample, from_genome)
        return self._list("/rules", options, extras)

    def iter_all(
        self,
        *,
        from_sample: str | None = None,
        from_genome: str | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every rule, following the cursors."""
        extras = _rule_filters(from_sample, from_genome)
        return self._iter("/rules", options, extras)

    def get(self, rule_id: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a rule's details."""
        return self._get(_rule_path(rule_id), options)

    def download(self, rule_id: str) -> Any:
        """Download a rule (returns bytes)."""
        return self._get(_rule_path(rule_id, "/download"))

    def list_matches(
        self,
        rule_id: str,
        *,
        outside_cluster: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of a rule's matches."""
        extras = {"outside_cluster": outside_cluster}
        return self._list(_rule_path(rule_id, "/matches"), options, extras)

    def iter_matches(
        self,
        rule_id: str,
        *,
        outside_cluster: bool | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every match of a rule."""
        extras = {"outside_cluster": outside_cluster}
        return self._iter(_rule_path(rule_id, "/matches"), options, extras)


def _project_path(project_id: str, tail: str = "") -> str:
    return f"/projects/{_segment(project_id)}{tail}"


def _member_filters(
    member_type: str | None, expand_mask: str | Sequence[str] | None
) -> dict[str, object]:
    return {"member_type": member_type, "expand_mask": expand_mask}


class V0ProjectsResource(_V0Area):
    """Projects and their members."""

    def get(self, project_id: str, **options: Unpack[V0ReadOptions]) -> Any:
        """Get a project's details."""
        return self._get(_project_path(project_id), options)

    def search(self, project_ids: Sequence[str]) -> Any:
        """Look up several projects at once by id."""
        return self._post("/projects/search", {"project_ids": list(project_ids)})

    def list_strains(self, project_id: str, **options: Unpack[V0ListOptions]) -> Any:
        """List one page of a project's strains (groups of similar samples)."""
        return self._list(_project_path(project_id, "/strains"), options, {})

    def iter_strains(
        self, project_id: str, **options: Unpack[V0ListOptions]
    ) -> Iterator[Any]:
        """Iterate every strain of a project."""
        return self._iter(_project_path(project_id, "/strains"), options, {})

    def update(self, project_id: str, *, name: str) -> Any:
        """Rename a project."""
        return self._requester.request(
            "PATCH", _project_path(project_id), json={"name": name}, service="v0"
        )

    def delete(self, project_id: str, *, force: bool | None = None) -> Any:
        """Delete a project; ``force`` is passed through as a query parameter."""
        return self._requester.request(
            "DELETE", _project_path(project_id), query={"force": force}, service="v0"
        )

    def list_members(
        self,
        project_id: str,
        *,
        member_type: str | None = None,
        expand_mask: str | Sequence[str] | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Any:
        """List one page of a project's members.

        ``member_type`` is e.g. ``sample``, ``genome`` or ``gene``;
        ``expand_mask="member"`` embeds each member's details.
        """
        extras = _member_filters(member_type, expand_mask)
        return self._list(_project_path(project_id, "/members"), options, extras)

    def iter_members(
        self,
        project_id: str,
        *,
        member_type: str | None = None,
        expand_mask: str | Sequence[str] | None = None,
        **options: Unpack[V0ListOptions],
    ) -> Iterator[Any]:
        """Iterate every member of a project."""
        extras = _member_filters(member_type, expand_mask)
        return self._iter(_project_path(project_id, "/members"), options, extras)

    def remove_member(
        self,
        project_id: str,
        member_type: str,
        member_id: str,
        *,
        force: bool | None = None,
    ) -> Any:
        """Remove a member; ``force`` is passed through as a query parameter."""
        tail = f"/members/{_segment(member_type)}/{_segment(member_id)}"
        return self._requester.request(
            "DELETE",
            _project_path(project_id, tail),
            query={"force": force},
            service="v0",
        )


class V0Resource(Resource):
    """The v0 ("v3/alpha") API, one attribute per area."""

    def __init__(self, requester: Requester) -> None:
        super().__init__(requester)
        self.platform = V0PlatformResource(requester)
        self.samples = V0SamplesResource(requester)
        self.genes = V0GenesResource(requester)
        self.genomes = V0GenomesResource(requester)
        self.clusters = V0ClustersResource(requester)
        self.rules = V0RulesResource(requester)
        self.projects = V0ProjectsResource(requester)
