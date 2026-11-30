"""Assemble a local FIBO review ZIP; never sends or publishes it."""
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from package_provider_kit import ROOT, package


def build():
    destination = ROOT / 'reports/STEPPE-FIBO-Review-Packet.zip'
    with tempfile.TemporaryDirectory(prefix='steppe-fibo-review-') as temporary:
        stage = Path(temporary)
        for source, target in [
            ('reports/STEPPE-FIBO-One-GPU-Pilot-Proposal.pdf', 'FIBO-Executive-Brief.pdf'),
            ('reports/STEPPE-FIBO-Technical-Appendix.pdf', 'FIBO-Technical-Appendix.pdf'),
            ('reports/STEPPE-FIBO-Five-Minute-Demo.html', 'STEPPE-Five-Minute-Demo.html'),
            ('reports/STEPPE-Reference-Evidence-Extract.json', 'Reference-Evidence-Extract.json'),
            ('docs/milestone4/DEMO-SCRIPT.md', 'Presenter-Script.md'),
            ('docs/milestone4/TECHNICAL-APPENDIX.md', 'Engineer-Commands.md'),
            ('docs/milestone4/COMPARATIVE-PROTOCOL.md', 'Comparative-Protocol.md'),
            ('docs/milestone4/LEGAL-AND-PERMISSIONS.md', 'Legal-and-Permissions.md'),
        ]:
            shutil.copyfile(ROOT / source, stage / target)
        kit = package(stage / 'STEPPE-Provider-Kit.tar')
        (stage / 'README.md').write_text('''# STEPPE / FIBO review packet
Private draft prepared30 November2026. Not sent or published. No private repository, account or server is needed to review these materials.

1. Read FIBO-Executive-Brief.pdf.
2. Open STEPPE-Five-Minute-Demo.html in a browser. It is a six-chapter, self-paced recorded-artifact presentation with five minutes of speaker notes. Arrow keys or Previous/Next navigate it. Nothing executes, uploads or calls a network service. It is not a video or live GPU session.
3. Engineers review the appendix PDF and Engineer-Commands.md, inspect the worker archive/source and compare its SHA with this packet's manifest before considering execution. Do not run from an unsolicited copy. Operator approval, known costs, a compatible isolated non-root host and contractual permissions are required.
4. Comparative-Protocol.md defines the experiment and causal/commercial limits. Legal-and-Permissions.md lists unresolved gates. Reference-Evidence-Extract.json is a disclosure-safe derived view; it excludes account/Pod/network/credential identifiers and is not the original complete private receipt or remote attestation.

The kit contains code, public workload and reference predictions, public model pins/notices and review docs. It contains no model weights, account keys or automatic installer. Preparation downloads large binaries/model files only on an operator-approved remote staging machine. No runtime, supplier quote or commercial relationship is guaranteed. Existing production infrastructure must not be terminated by this kit. The owner has authorized no new spending, deployment, publication or outreach.
''')
        hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(stage.iterdir()) if p.is_file()}
        (stage / 'MANIFEST.json').write_text(json.dumps({'files': hashes, 'provider_kit': kit,
            'status': 'prepared for owner review; no transfer or execution authorized'}, sort_keys=True, indent=2) + '\n')
        with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(stage.iterdir()):
                archive.write(file, file.name)
    return {'path': str(destination.relative_to(ROOT)), 'bytes': destination.stat().st_size,
            'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'uploaded': False}


if __name__ == '__main__':
    print(json.dumps(build(), indent=2))
