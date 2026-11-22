"""Run the Postman collections with Newman."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import click

POSTMAN_DIR = Path(__file__).resolve().parent.parent
COLLECTIONS_DIR = POSTMAN_DIR / 'collections'
SCRIPTS_DIR = POSTMAN_DIR / 'scripts'
ENVIRONMENT_FILE = POSTMAN_DIR / 'environments' / 'local.postman_environment.json'
COLLECTION_SUFFIX = '.postman_collection.json'
SETUP_COLLECTION = COLLECTIONS_DIR / f'setup{COLLECTION_SUFFIX}'
FEATURES = sorted(
    path.name.removesuffix(COLLECTION_SUFFIX)
    for path in COLLECTIONS_DIR.glob(f'*{COLLECTION_SUFFIX}')
    if path != SETUP_COLLECTION
)

FILE_GENERATORS = ('make_media_files.py',)


@click.command(help='Run the Postman collections against a running server.')
@click.argument('features', nargs=-1, type=click.Choice(choices=FEATURES), metavar='[FEATURES]...')
@click.option('--admin-login', envvar='ADMIN_LOGIN', help='Admin e-mail [env: ADMIN_LOGIN].')
@click.option('--admin-password', envvar='ADMIN_PASSWORD', help='Admin password [env: ADMIN_PASSWORD].')
def main(features: tuple[str, ...], admin_login: str | None, admin_password: str | None) -> None:
    """Run the Postman collections against a running server."""
    collections = [COLLECTIONS_DIR / f'{feature}{COLLECTION_SUFFIX}' for feature in features or FEATURES]
    npx = find_npx()
    generate_files()

    credentials = []
    if admin_login:
        credentials += ['--env-var', f'admin_login={admin_login}']
    if admin_password:
        credentials += ['--env-var', f'admin_password={admin_password}']

    with tempfile.TemporaryDirectory() as temp_dir:
        prepared = Path(temp_dir) / 'environment.json'
        # Run setup collection
        if not newman(
            npx, SETUP_COLLECTION, ENVIRONMENT_FILE, *credentials, '--export-environment', prepared
        ):
            raise click.ClickException(
                'Setup failed: check that the server is running and the admin login is right.'
            )
        # Run other collections
        failed = [collection.name for collection in collections if not newman(npx, collection, prepared)]

    if failed:
        raise click.ClickException(f'Failed: {", ".join(failed)}')
    click.secho(f'All {len(collections)} collection(s) passed.', fg='green')


def find_npx() -> str:
    """Return the path of ``npx``."""
    npx = shutil.which('npx')
    if npx is None:
        raise click.ClickException('npx was not found: install Node.js')
    return npx


def generate_files() -> None:
    """Run the helping scripts, e.g. making media files."""
    for name in FILE_GENERATORS:
        click.secho(f'== Generating files: {name}', bold=True)
        subprocess.run([sys.executable, SCRIPTS_DIR / name], check=True)


def newman(npx: str, collection: Path, environment: Path, *extra: str | Path) -> bool:
    """Run one collection with Newman."""
    click.secho(f'== Running {collection.name}', bold=True)
    command = [
        npx,
        '--yes', 'newman', 'run', collection,
        '--environment', environment,
        '--working-dir', POSTMAN_DIR,
        *extra,
    ]  # fmt: skip
    return subprocess.run(command).returncode == 0


if __name__ == '__main__':
    main()
