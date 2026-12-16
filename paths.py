"""Shared paths and runtime configuration for the Differential Diagnosis pipeline.

Extracted base-game inputs, helper tools and build outputs live under WORK
(default: <repo>/work, override with QZ_WORK). That directory is gitignored;
see README.md for the expected layout.

Environment variables
---------------------
QZ_WORK       working directory (default: <repo>/work)
QZ_AES_KEY    game AES key passed to retoc and CUE4Parse (required for build/verify)
QZ_JMAP       path to the QZSim mappings file (default: <work>/qz/QZSim.jmap)
QZ_BASE_PAKS  base-game Paks directory (default: <work>/BasePaks)
QZ_RETOC      retoc executable (default: retoc on PATH, else <work>/retoc/retoc.exe)
QZ_DOTNET     dotnet executable (default: dotnet)
QZ_UASSETTOOL DLL for UAssetTool (default: tools/UAssetTool/bin/.../UAssetTool.dll)
QZ_CUETOOL    DLL for CueTool (default: tools/CueTool/bin/.../CueTool.dll)
"""
import os
import shutil

REPO = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.environ.get('QZ_WORK', os.path.join(REPO, 'work')))
MODEL_DIR = os.path.join(REPO, 'model')
TOOLS_DIR = os.path.join(REPO, 'tools')

# Extracted base-game inputs (never committed)
QZ = os.path.join(WORK, 'qz')
UAPI_DIR = os.path.join(QZ, 'json', 'uapi')
LEGACY_DIR = os.path.join(QZ, 'legacy_probe')
JMAP = os.environ.get('QZ_JMAP', os.path.join(QZ, 'QZSim.jmap'))
BASEP = os.environ.get('QZ_BASE_PAKS', os.path.join(WORK, 'BasePaks'))

# Build tree
BUILD = os.path.join(QZ, 'build')
ZEN = os.path.join(BUILD, 'zen')
LEG_IN = os.path.join(BUILD, 'legacy_in')
LEG_OUT = os.path.join(BUILD, 'legacy_out')
EDITED_JSON = os.path.join(BUILD, 'edited_json')
PATCH_STAGE = os.path.join(BUILD, 'patch_stage')
DECODED_BASE = os.path.join(BUILD, 'decoded_base')
DECODED_PATCHED = os.path.join(BUILD, 'decoded_patched')
PKGLIST = os.path.join(BUILD, 'pkglist.txt')

# Compiled-container audit / simulation tree
AUDIT = os.path.join(QZ, 'audit')
AUDIT_DECODED = os.path.join(AUDIT, 'decoded_container')
COMPILED_MODEL = os.path.join(AUDIT, 'compiled_model.json')

# Output container name
PATCH_NAME = 'DifferentialDiagnosis_P'
ZEN_UTOC = os.path.join(ZEN, PATCH_NAME + '.utoc')


def _env(name, default):
    return os.environ.get(name, default)


RETOC = _env('QZ_RETOC', shutil.which('retoc') or os.path.join(WORK, 'retoc', 'retoc.exe'))
DOTNET = _env('QZ_DOTNET', 'dotnet')
UASSETTOOL_DLL = _env('QZ_UASSETTOOL', os.path.join(TOOLS_DIR, 'UAssetTool', 'bin', 'Debug', 'net10.0', 'UAssetTool.dll'))
CUETOOL_DLL = _env('QZ_CUETOOL', os.path.join(TOOLS_DIR, 'CueTool', 'bin', 'Debug', 'net10.0', 'CueTool.dll'))


def aes_key():
    """Return the game AES key from QZ_AES_KEY or exit with a clear message."""
    key = os.environ.get('QZ_AES_KEY', '').strip()
    if not key:
        raise SystemExit(
            'QZ_AES_KEY is not set. Export the AES key for your own game copy in the '
            'environment before running build/verify scripts (see README.md).'
        )
    return key


def build_pkglist():
    """Return [(package path, asset name)] for every patched asset in build/legacy_out."""
    rows = []
    for root, _dirs, files in os.walk(LEG_OUT):
        for f in files:
            if not f.endswith('.uasset'):
                continue
            rel = os.path.relpath(os.path.join(root, f), LEG_OUT).replace('\\', '/')
            if not rel.startswith('QZSim/Content/'):
                raise RuntimeError('unexpected legacy_out path: ' + rel)
            pkg = '/Game/' + rel[len('QZSim/Content/'):-len('.uasset')]
            rows.append((pkg, f[:-7]))
    rows.sort(key=lambda x: x[1])
    return rows
