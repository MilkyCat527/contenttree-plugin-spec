"""Conformance guards for additive structured H5 skin outputs (include_skin_outputs)."""
from __future__ import annotations

import copy
import hashlib
import json

MANIFEST_ID = "https://schemas.contenttree.dev/plugin-spec/manifest.schema.json"
V3_REQUEST_ID = "https://schemas.contenttree.dev/plugin-spec/v3/invoke-request.schema.json"


def _base_manifest(input_contract: dict) -> dict:
    return {
        "manifest_version": 1,
        "plugin_id": "com.example.exporter",
        "name": "Exporter",
        "version": "1.0.0",
        "publisher": "Example",
        "license": "Apache-2.0",
        "runtime": {"type": "http-remote"},
        "supported_contract_versions": [1, 2, 3],
        "capabilities": {"payload_pull": True},
        "endpoints": {
            "invoke": "/actions",
            "operation_status": "/operations/{operation_id}",
        },
        "scopes": ["tree:export:read"],
        "extension_points": [
            {
                "type": "review-export-action",
                "action_id": "export",
                "label": "Export",
                "completion_mode": "deferred",
                "interaction_mode": "launch_url",
                "input_contract": input_contract,
                "timeout_seconds": 20,
            }
        ],
    }


def test_include_skin_outputs_requires_include_skin_html(validator_factory, schema_by_id):
    validator = validator_factory(schema_by_id[MANIFEST_ID])

    assert validator.is_valid(
        _base_manifest({"format": "json", "schema_version": 1, "include_skin_html": True, "include_skin_outputs": True})
    )
    assert validator.is_valid(
        _base_manifest({"format": "json", "schema_version": 1, "include_skin_outputs": False})
    )
    assert validator.is_valid(
        _base_manifest({"format": "json", "schema_version": 1, "include_skin_html": False, "include_skin_outputs": False})
    )
    assert not validator.is_valid(
        _base_manifest({"format": "json", "schema_version": 1, "include_skin_outputs": True})
    )
    assert not validator.is_valid(
        _base_manifest({"format": "json", "schema_version": 1, "include_skin_html": False, "include_skin_outputs": True})
    )


def test_v3_invoke_accepts_additive_structured_skin_outputs_and_diagnostics(validator_factory, schema_by_id):
    validator = validator_factory(schema_by_id[V3_REQUEST_ID])
    tree = {
        "tree_id": "tree-1",
        "tree_name": "Sample",
        "nodes": [
            {
                "id": "n-1",
                "name": "Lesson 1",
                "node_type": "leaf",
                "generated_content": "Body",
                "status": "completed",
                "skin_html": "<!DOCTYPE html><html><body>whole</body></html>",
                "skin_format": "parts_v2",
                "skin_design_mode": "unbounded",
                "skin_outputs": [
                    {
                        "key": "slides",
                        "title": "Slides",
                        "html": "<!DOCTYPE html><html><body>slides</body></html>",
                        "scripts": True,
                        "unbounded": True,
                        "part_ids": ["p1"],
                    },
                    {
                        "key": "quiz",
                        "title": "Quiz",
                        "html": "<!DOCTYPE html><html><body>quiz</body></html>",
                        "scripts": True,
                        "unbounded": False,
                        "part_ids": ["p2"],
                    },
                ],
                "children": [],
            },
            {
                "id": "n-2",
                "name": "Lesson 2",
                "node_type": "leaf",
                "generated_content": "Fallback",
                "status": "completed",
                "skin_skipped_reason": "media_delivery_not_supported",
                "children": [],
            },
        ],
    }
    tree_bytes = json.dumps(tree, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = {
        "contract_version": 3,
        "invocation_id": "inv-structured-skin-001",
        "action_id": "export",
        "user": {"id": "user-1"},
        "project_id": "proj-1",
        "source": {"tree_id": "tree-1", "snapshot_id": "snap-1", "run_id": "run-1"},
        "payload": {
            "mode": "inline",
            "media_type": "application/json",
            "sha256": hashlib.sha256(tree_bytes).hexdigest(),
            "size_bytes": len(tree_bytes),
            "data": tree,
        },
        "skin": {
            "usage_id": None,
            "run_id": "run-1",
            "matched_nodes": 1,
            "total_nodes": 2,
            "skin_merged": True,
            "resolved_mode": "merged",
            "output_pages_count": 2,
            "skipped_nodes": [{"node_id": "n-2", "reason": "media_delivery_not_supported"}],
        },
        "host_api_base_url": "https://host.example.com",
    }
    assert validator.is_valid(request)

    # Reject unknown top-level field outside the closed v3 request envelope
    bad = copy.deepcopy(request)
    bad["skin_outputs"] = []
    assert not validator.is_valid(bad)
