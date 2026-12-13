# FSA repository identity alignment

The Suite keeps its source, generation and distribution-feed registries as the operational configuration. FSA's repository identity registry is the cross-repository identity authority for immutable GitHub repository IDs and role/generation classification.

Run the alignment check after obtaining both repositories:

```sh
python scripts/validate_identity_alignment.py --identity-registry /path/to/fork-sync-all/config/penguins-eggs-repository-identity.json
```

The validator checks:
- the Suite control-plane identity and role;
- the next and legacy backend names against FSA immutable identity records and generation classifications;
- agreement between backend source pins/mount paths and the Suite source manifest;
- feed classification and strict separation of feed repositories from application code sources;
- duplicate immutable IDs and duplicate current locators.

The check is read-only. It does not import files, rewrite manifests, authorize repository mutations, verify licenses/signatures, or authorize renames. A successful result is identity/role/pin consistency evidence only.
