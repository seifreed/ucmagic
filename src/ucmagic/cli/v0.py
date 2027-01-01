"""`ucmagic v0` commands: the v0 ("v3/alpha") API, one sub-group per area."""

import argparse
import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, cast

from ucmagic.cli.common import Handler, Subparsers, add_command, add_group
from ucmagic.resources.v0 import V0ListOptions, V0ReadOptions

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

_READ_KEYS = ("read_mask", "dynamic_mask")
_LIST_KEYS = (*_READ_KEYS, "cursor", "limit", "include_total", "order_by")


def _given(args: argparse.Namespace, keys: tuple[str, ...]) -> dict[str, Any]:
    values = {key: getattr(args, key) for key in keys}
    return {key: value for key, value in values.items() if value not in (None, False)}


def _read_options(args: argparse.Namespace) -> V0ReadOptions:
    return cast(V0ReadOptions, _given(args, _READ_KEYS))


def _list_options(args: argparse.Namespace) -> V0ListOptions:
    return cast(V0ListOptions, _given(args, _LIST_KEYS))


def _page_or_all(
    args: argparse.Namespace,
    page: Callable[..., Any],
    every: Callable[..., Any],
    *ids: str,
    **extras: Any,
) -> Any:
    fetch = every if args.all else page
    return fetch(*ids, **extras, **_list_options(args))


def _add_read_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--read-mask", help="comma separated keys to return")
    parser.add_argument(
        "--dynamic-mask", help="comma separated dynamic fields to compute"
    )


def _add_list_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--all", action="store_true", help="follow every cursor")
    parser.add_argument("--cursor", help="cursor of the page to fetch")
    parser.add_argument("--limit", type=int, help="items per page")
    parser.add_argument(
        "--include-total", action="store_true", help="also count every item"
    )
    parser.add_argument("--order-by", help="comma separated sort keys")
    _add_read_options(parser)


def _command(
    group: Subparsers, name: str, handler: Handler, help_text: str, *ids: str
) -> argparse.ArgumentParser:
    parser = add_command(group, name, handler, help_text)
    for dest in ids:
        parser.add_argument(dest, help=dest.replace("_", " "))
    return parser


def _list_command(
    group: Subparsers, name: str, handler: Handler, help_text: str, *ids: str
) -> argparse.ArgumentParser:
    parser = _command(group, name, handler, help_text, *ids)
    _add_list_options(parser)
    return parser


def _read_command(
    group: Subparsers, name: str, handler: Handler, help_text: str, *ids: str
) -> argparse.ArgumentParser:
    parser = _command(group, name, handler, help_text, *ids)
    _add_read_options(parser)
    return parser


def _json_object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("expected a JSON object")
    return value


def _platform_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.platform.get()


def _platform_capabilities(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.platform.capabilities()


def _register_platform(areas: Subparsers) -> None:
    group = add_group(areas, "platform", "platform information")
    _command(group, "get", _platform_get, "get platform information")
    _command(group, "capabilities", _platform_capabilities, "list supported operations")


def _samples_list(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(args, samples.list, samples.iter_all, scope=args.scope)


def _samples_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.get(args.sample_hash, **_read_options(args))


def _samples_avscan(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.avscan(args.sample_hash)


def _samples_cluster(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.cluster(args.sample_hash)


def _samples_rule(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.rule(args.sample_hash)


def _samples_verdict(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.verdict(args.sample_hash)


def _samples_clones(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_clones, samples.iter_clones, args.sample_hash
    )


def _samples_functions(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_functions, samples.iter_functions, args.sample_hash
    )


def _samples_genes(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args,
        samples.list_genes,
        samples.iter_genes,
        args.sample_hash,
        only_significant=args.only_significant or None,
    )


def _samples_labels(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_labels, samples.iter_labels, args.sample_hash
    )


def _samples_similar(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_similar, samples.iter_similar, args.sample_hash
    )


def _samples_strings(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_strings, samples.iter_strings, args.sample_hash
    )


def _samples_children(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_children, samples.iter_children, args.sample_hash
    )


def _samples_licenses(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_licenses, samples.iter_licenses, args.sample_hash
    )


def _samples_projects(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args, samples.list_projects, samples.iter_projects, args.sample_hash
    )


def _samples_vulnerabilities(client: "UCMagic", args: argparse.Namespace) -> Any:
    samples = client.v0.samples
    return _page_or_all(
        args,
        samples.list_vulnerabilities,
        samples.iter_vulnerabilities,
        args.sample_hash,
        severity=args.severity,
    )


def _samples_function(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.get_function(
        args.sample_hash,
        args.function_offset,
        expand_mask=args.expand_mask,
        **_read_options(args),
    )


def _samples_details(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.details(args.sample_hash)


def _samples_pipeline_status(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.pipeline(args.sample_hash)


def _samples_search(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.search(
        args.sample_hashes, expand_mask=args.expand_mask, **_read_options(args)
    )


def _samples_requeue(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.requeue(args.sample_hashes)


def _samples_download(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.download(args.sample_hash)


def _samples_pipeline(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.samples.run_pipeline(args.sample_hash, args.pipeline_options)


def _add_only_significant(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--only-significant", action="store_true", help="only significant genes"
    )


def _add_expand_mask(parser: argparse.ArgumentParser, example: str) -> None:
    parser.add_argument(
        "--expand-mask", help=f"comma separated relations to embed, e.g. {example}"
    )


def _comma_list(text: str) -> list[str]:
    return [item for item in text.split(",") if item]


def _register_sample_lookups(group: Subparsers) -> None:
    parser = _read_command(
        group,
        "get-function",
        _samples_function,
        "get one function of a sample",
        "sample_hash",
        "function_offset",
    )
    _add_expand_mask(parser, "gene")
    parser = _read_command(
        group, "search", _samples_search, "look up several samples by hash"
    )
    parser.add_argument("sample_hashes", nargs="+", help="sample hashes")
    _add_expand_mask(parser, "projects,children")
    parser = _command(
        group, "requeue", _samples_requeue, "requeue several samples for analysis"
    )
    parser.add_argument("sample_hashes", nargs="+", help="sample hashes")
    parser = _list_command(
        group,
        "list-vulnerabilities",
        _samples_vulnerabilities,
        "list a sample's vulnerabilities",
        "sample_hash",
    )
    parser.add_argument(
        "--severity",
        type=_comma_list,
        help="comma separated levels, e.g. critical,high",
    )


def _register_samples(areas: Subparsers) -> None:
    group = add_group(areas, "samples", "samples and their analysis results")
    parser = _list_command(group, "list", _samples_list, "list samples")
    parser.add_argument("--scope", help="sample scope, e.g. all")
    _read_command(group, "get", _samples_get, "get a sample", "sample_hash")
    for name, handler, help_text in (
        ("avscan", _samples_avscan, "get a sample's antivirus scan"),
        ("cluster", _samples_cluster, "get a sample's cluster"),
        ("rule", _samples_rule, "get a sample's rule"),
        ("verdict", _samples_verdict, "get a sample's verdict"),
        ("download", _samples_download, "download a sample's binary"),
        ("details", _samples_details, "get a sample's file-format details"),
        ("pipeline", _samples_pipeline_status, "get a sample's pipeline state"),
    ):
        _command(group, name, handler, help_text, "sample_hash")
    for name, handler, help_text in (
        ("list-clones", _samples_clones, "list a sample's clones"),
        ("list-functions", _samples_functions, "list a sample's functions"),
        ("list-labels", _samples_labels, "list a sample's labels"),
        ("list-similar", _samples_similar, "list samples similar to a sample"),
        ("list-strings", _samples_strings, "list a sample's strings"),
        ("list-children", _samples_children, "list a sample's children"),
        ("list-licenses", _samples_licenses, "list a sample's licenses"),
        ("list-projects", _samples_projects, "list a sample's projects"),
    ):
        _list_command(group, name, handler, help_text, "sample_hash")
    _register_sample_lookups(group)
    parser = _list_command(
        group, "list-genes", _samples_genes, "list a sample's genes", "sample_hash"
    )
    _add_only_significant(parser)
    parser = _command(
        group,
        "run-pipeline",
        _samples_pipeline,
        "run a sample's pipeline",
        "sample_hash",
    )
    parser.add_argument(
        "--options",
        dest="pipeline_options",
        type=_json_object,
        default={},
        help="pipeline options as a JSON object (default: {})",
    )


def _genes_list(client: "UCMagic", args: argparse.Namespace) -> Any:
    genes = client.v0.genes
    return _page_or_all(args, genes.list, genes.iter_all)


def _genes_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.genes.get(args.gene_hash, **_read_options(args))


def _genes_genomes(client: "UCMagic", args: argparse.Namespace) -> Any:
    genes = client.v0.genes
    return _page_or_all(args, genes.list_genomes, genes.iter_genomes, args.gene_hash)


def _genes_samples(client: "UCMagic", args: argparse.Namespace) -> Any:
    genes = client.v0.genes
    return _page_or_all(args, genes.list_samples, genes.iter_samples, args.gene_hash)


def _register_genes(areas: Subparsers) -> None:
    group = add_group(areas, "genes", "genes and where they occur")
    _list_command(group, "list", _genes_list, "list genes")
    _read_command(group, "get", _genes_get, "get a gene", "gene_hash")
    _list_command(
        group, "list-genomes", _genes_genomes, "list genomes with a gene", "gene_hash"
    )
    _list_command(
        group, "list-samples", _genes_samples, "list samples with a gene", "gene_hash"
    )


def _genomes_list(client: "UCMagic", args: argparse.Namespace) -> Any:
    genomes = client.v0.genomes
    return _page_or_all(args, genomes.list, genomes.iter_all)


def _genomes_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.genomes.get(args.genome_id, **_read_options(args))


def _genomes_genes(client: "UCMagic", args: argparse.Namespace) -> Any:
    genomes = client.v0.genomes
    return _page_or_all(
        args,
        genomes.list_genes,
        genomes.iter_genes,
        args.genome_id,
        only_significant=args.only_significant or None,
    )


def _genomes_samples(client: "UCMagic", args: argparse.Namespace) -> Any:
    genomes = client.v0.genomes
    return _page_or_all(
        args, genomes.list_samples, genomes.iter_samples, args.genome_id
    )


def _genomes_similar(client: "UCMagic", args: argparse.Namespace) -> Any:
    genomes = client.v0.genomes
    return _page_or_all(
        args, genomes.list_similar, genomes.iter_similar, args.genome_id
    )


def _register_genomes(areas: Subparsers) -> None:
    group = add_group(areas, "genomes", "genomes and their relations")
    _list_command(group, "list", _genomes_list, "list genomes")
    _read_command(group, "get", _genomes_get, "get a genome", "genome_id")
    parser = _list_command(
        group, "list-genes", _genomes_genes, "list a genome's genes", "genome_id"
    )
    _add_only_significant(parser)
    _list_command(
        group,
        "list-samples",
        _genomes_samples,
        "list samples with a genome",
        "genome_id",
    )
    _list_command(
        group, "list-similar", _genomes_similar, "list similar genomes", "genome_id"
    )


def _clusters_list(client: "UCMagic", args: argparse.Namespace) -> Any:
    clusters = client.v0.clusters
    return _page_or_all(args, clusters.list, clusters.iter_all)


def _clusters_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.clusters.get(args.cluster_id, **_read_options(args))


def _clusters_samples(client: "UCMagic", args: argparse.Namespace) -> Any:
    clusters = client.v0.clusters
    return _page_or_all(
        args, clusters.list_samples, clusters.iter_samples, args.cluster_id
    )


def _clusters_significant_genes(client: "UCMagic", args: argparse.Namespace) -> Any:
    clusters = client.v0.clusters
    return _page_or_all(
        args,
        clusters.list_significant_genes,
        clusters.iter_significant_genes,
        args.cluster_id,
    )


def _register_clusters(areas: Subparsers) -> None:
    group = add_group(areas, "clusters", "clusters of related samples")
    _list_command(group, "list", _clusters_list, "list clusters")
    _read_command(group, "get", _clusters_get, "get a cluster", "cluster_id")
    _list_command(
        group,
        "list-samples",
        _clusters_samples,
        "list a cluster's samples",
        "cluster_id",
    )
    _list_command(
        group,
        "list-significant-genes",
        _clusters_significant_genes,
        "list a cluster's significant genes",
        "cluster_id",
    )


def _rules_list(client: "UCMagic", args: argparse.Namespace) -> Any:
    rules = client.v0.rules
    return _page_or_all(
        args,
        rules.list,
        rules.iter_all,
        from_sample=args.from_sample,
        from_genome=args.from_genome,
    )


def _rules_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.rules.get(args.rule_id, **_read_options(args))


def _rules_download(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.rules.download(args.rule_id)


def _rules_matches(client: "UCMagic", args: argparse.Namespace) -> Any:
    rules = client.v0.rules
    return _page_or_all(
        args,
        rules.list_matches,
        rules.iter_matches,
        args.rule_id,
        outside_cluster=args.outside_cluster or None,
    )


def _register_rules(areas: Subparsers) -> None:
    group = add_group(areas, "rules", "detection rules and their matches")
    parser = _list_command(group, "list", _rules_list, "list rules")
    parser.add_argument("--from-sample", help="only rules from this sample hash")
    parser.add_argument("--from-genome", help="only rules from this genome id")
    _read_command(group, "get", _rules_get, "get a rule", "rule_id")
    _command(group, "download", _rules_download, "download a rule", "rule_id")
    parser = _list_command(
        group, "list-matches", _rules_matches, "list a rule's matches", "rule_id"
    )
    parser.add_argument(
        "--outside-cluster",
        action="store_true",
        help="only matches outside the rule's cluster",
    )


def _projects_get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.projects.get(args.project_id, **_read_options(args))


def _projects_search(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.projects.search(args.project_ids)


def _projects_strains(client: "UCMagic", args: argparse.Namespace) -> Any:
    projects = client.v0.projects
    return _page_or_all(
        args, projects.list_strains, projects.iter_strains, args.project_id
    )


def _projects_update(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.projects.update(args.project_id, name=args.name)


def _projects_delete(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.projects.delete(args.project_id, force=args.force or None)


def _projects_members(client: "UCMagic", args: argparse.Namespace) -> Any:
    projects = client.v0.projects
    return _page_or_all(
        args,
        projects.list_members,
        projects.iter_members,
        args.project_id,
        member_type=args.member_type,
        expand_mask=args.expand_mask,
    )


def _projects_remove_member(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.v0.projects.remove_member(
        args.project_id, args.member_type, args.member_id, force=args.force or None
    )


def _add_force(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--force", action="store_true", help="confirm the deletion")


def _register_projects(areas: Subparsers) -> None:
    group = add_group(areas, "projects", "projects and their members")
    _read_command(group, "get", _projects_get, "get a project", "project_id")
    parser = _command(
        group, "search", _projects_search, "look up several projects by id"
    )
    parser.add_argument("project_ids", nargs="+", help="project ids")
    _list_command(
        group,
        "list-strains",
        _projects_strains,
        "list a project's strains",
        "project_id",
    )
    parser = _command(
        group, "update", _projects_update, "rename a project", "project_id"
    )
    parser.add_argument("--name", required=True, help="new project name")
    parser = _command(
        group, "delete", _projects_delete, "delete a project", "project_id"
    )
    _add_force(parser)
    parser = _list_command(
        group,
        "list-members",
        _projects_members,
        "list a project's members",
        "project_id",
    )
    parser.add_argument("--member-type", help="only members of this kind, e.g. sample")
    _add_expand_mask(parser, "member")
    parser = _command(
        group,
        "remove-member",
        _projects_remove_member,
        "remove a project member",
        "project_id",
        "member_type",
        "member_id",
    )
    _add_force(parser)


def register(subparsers: Subparsers) -> None:
    """Register the `v0` command group."""
    areas = add_group(subparsers, "v0", "v0 (v3/alpha) API")
    _register_platform(areas)
    _register_samples(areas)
    _register_genes(areas)
    _register_genomes(areas)
    _register_clusters(areas)
    _register_rules(areas)
    _register_projects(areas)
